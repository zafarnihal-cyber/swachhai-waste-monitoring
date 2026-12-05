import math
from ortools.constraint_solver import pywrapcp, routing_enums_pb2


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    # 1.32x urban road tortuosity factor for Indian city streets
    return 2 * r * math.asin(math.sqrt(a)) * 1.32


class DynamicRouteOptimizer:
    def __init__(self, fill_threshold_pct: float = 65.0):
        self.fill_threshold_pct = fill_threshold_pct

    def solve(self, bins: list, trucks: list, predictions_map: dict[str, float]) -> dict:
        if not bins or not trucks:
            return {
                "algorithm": "Google OR-Tools CVRP + LightGBM Urgency Filter",
                "bins_selected": 0,
                "bins_skipped_low_fill": 0,
                "static_distance_km": 0.0,
                "optimized_distance_km": 0.0,
                "fuel_saved_pct": 0.0,
                "co2_saved_kg": 0.0,
                "routes": [],
            }

        # Municipal depot (Central Transfer Station)
        depot = {"lat": 12.9895, "lng": 77.5565}

        # Static baseline visits every bin sequentially
        all_coords = [depot] + [{"lat": b.lat, "lng": b.lng} for b in bins]
        static_dist = 0.0
        for i in range(len(all_coords) - 1):
            static_dist += haversine_km(
                all_coords[i]["lat"], all_coords[i]["lng"],
                all_coords[i + 1]["lat"], all_coords[i + 1]["lng"],
            )
        static_dist += haversine_km(all_coords[-1]["lat"], all_coords[-1]["lng"], depot["lat"], depot["lng"])

        # Filter bins by predicted fill threshold or high priority (hospitals/markets)
        active_bins = []
        skipped_count = 0
        for b in bins:
            pred = predictions_map.get(b.id, b.predicted_8h_pct)
            if pred >= self.fill_threshold_pct or (b.priority_weight >= 1.4 and pred >= 50.0):
                active_bins.append((b, pred))
            else:
                skipped_count += 1

        if not active_bins:
            return {
                "algorithm": "Google OR-Tools CVRP + LightGBM Urgency Filter",
                "bins_selected": 0,
                "bins_skipped_low_fill": skipped_count,
                "static_distance_km": round(static_dist, 2),
                "optimized_distance_km": 0.0,
                "fuel_saved_pct": 100.0,
                "co2_saved_kg": round(static_dist * 0.85, 1),
                "routes": [],
            }

        nodes = [depot] + [{"lat": b.lat, "lng": b.lng} for b, _ in active_bins]
        demands = [0] + [int((pred / 100.0) * b.capacity_liters * 0.45) for b, pred in active_bins]
        num_nodes = len(nodes)
        num_vehicles = len(trucks)

        # Build integer distance matrix in meters
        dist_matrix = [[0] * num_nodes for _ in range(num_nodes)]
        for i in range(num_nodes):
            for j in range(num_nodes):
                if i != j:
                    dist_matrix[i][j] = int(
                        haversine_km(nodes[i]["lat"], nodes[i]["lng"], nodes[j]["lat"], nodes[j]["lng"]) * 1000
                    )

        manager = pywrapcp.RoutingIndexManager(num_nodes, num_vehicles, 0)
        routing = pywrapcp.RoutingModel(manager)

        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return dist_matrix[from_node][to_node]

        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

        def demand_callback(from_index):
            from_node = manager.IndexToNode(from_index)
            return demands[from_node]

        demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
        routing.AddDimensionWithVehicleCapacity(
            demand_callback_index,
            0,
            [t.capacity_kg for t in trucks],
            True,
            "Capacity",
        )

        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.time_limit.FromSeconds(1)

        solution = routing.SolveWithParameters(search_parameters)

        truck_routes = []
        total_opt_dist_km = 0.0

        if solution:
            for v_idx, truck in enumerate(trucks):
                index = routing.Start(v_idx)
                route_dist_m = 0
                route_load = 0
                stops = []
                seq = 1
                while not routing.IsEnd(index):
                    node_idx = manager.IndexToNode(index)
                    if node_idx > 0:
                        b, pred = active_bins[node_idx - 1]
                        load_kg = demands[node_idx]
                        route_load += load_kg
                        stops.append({
                            "sequence": seq,
                            "bin_id": b.id,
                            "name": b.name,
                            "zone_type": b.zone_type,
                            "predicted_fill_pct": round(pred, 1),
                            "estimated_load_kg": load_kg,
                            "lat": b.lat,
                            "lng": b.lng,
                        })
                        seq += 1
                    prev_index = index
                    index = solution.Value(routing.NextVar(index))
                    route_dist_m += routing.GetArcCostForVehicle(prev_index, index, v_idx)

                dist_km = round(route_dist_m / 1000.0, 2)
                total_opt_dist_km += dist_km
                truck_routes.append({
                    "truck_id": truck.id,
                    "registration_no": truck.registration_no,
                    "driver_name": truck.driver_name,
                    "total_distance_km": dist_km,
                    "total_load_kg": route_load,
                    "stops": stops,
                })

        saved_km = max(0.0, static_dist - total_opt_dist_km)
        fuel_saved_pct = round((saved_km / static_dist) * 100.0, 1) if static_dist > 0 else 0.0
        # ~0.85 kg CO2 saved per km of heavy municipal compactor truck avoided
        co2_saved = round(saved_km * 0.85, 1)

        return {
            "algorithm": "Google OR-Tools CVRP (Guided Local Search) + LightGBM Urgency Filter",
            "bins_selected": len(active_bins),
            "bins_skipped_low_fill": skipped_count,
            "static_distance_km": round(static_dist, 2),
            "optimized_distance_km": round(total_opt_dist_km, 2),
            "fuel_saved_pct": fuel_saved_pct,
            "co2_saved_kg": co2_saved,
            "routes": truck_routes,
        }
