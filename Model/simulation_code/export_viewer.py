"""Make a standalone browser viewer from the saved simulation results."""

import argparse
import csv
import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import meshio
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


PROJECT_DIR = Path(__file__).resolve().parent
TET_FACES = np.array(((1, 2, 3), (0, 2, 3), (0, 1, 3), (0, 1, 2)))
TET_EDGES = tuple(combinations(range(4), 2))


@dataclass(frozen=True)
class Section:
    points: np.ndarray
    faces: np.ndarray
    edges: np.ndarray
    weights: np.ndarray

    def interpolate(self, field: np.ndarray) -> np.ndarray:
        return (1 - self.weights) * field[self.edges[:, 0]] + self.weights * field[self.edges[:, 1]]


def exterior(points: np.ndarray, tets: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return point indices, compact oriented faces and owning cell indices."""
    faces = tets[:, TET_FACES].reshape(-1, 3)
    _, first, counts = np.unique(
        np.sort(faces, axis=1), axis=0, return_index=True, return_counts=True
    )
    if np.any(counts > 2):
        raise ValueError("The tetrahedral mesh has faces with more than two adjacent cells.")

    boundary = first[counts == 1]
    surface = faces[boundary]
    owners = boundary // 4
    opposite = points[tets[owners, boundary % 4]]
    face_points = points[surface]
    normals = np.cross(face_points[:, 1] - face_points[:, 0], face_points[:, 2] - face_points[:, 0])
    inward = np.einsum("ij,ij->i", normals, opposite - face_points[:, 0]) > 0
    surface[inward] = surface[inward, ::-1]
    used, compact = np.unique(surface, return_inverse=True)
    return used, compact.reshape(-1, 3), owners


def center_section(points: np.ndarray, tets: np.ndarray) -> Section:
    """Intersect tetrahedra with x=0 and preserve interpolation on shared edges."""
    signed_x = points[:, 0].copy()
    signed_x[np.abs(signed_x) < 1e-8] = 0.0  # Coordinates are in micrometers.
    cell_x = signed_x[tets]
    cut_cells = tets[(cell_x.min(axis=1) <= 0) & (cell_x.max(axis=1) >= 0)]
    point_index: dict[tuple[int, int], int] = {}
    positions = []
    sources = []
    weights = []
    triangles = []
    seen = set()

    for tet in cut_cells:
        values = signed_x[tet]
        intersections = [(int(vertex), int(vertex)) for vertex in tet[values == 0]]
        for first, second in TET_EDGES:
            if values[first] * values[second] < 0:
                intersections.append(tuple(sorted((int(tet[first]), int(tet[second])))))
        if len(intersections) < 3:
            continue

        polygon = []
        for edge in intersections:
            if edge not in point_index:
                start, end = edge
                weight = 0.0 if start == end else -signed_x[start] / (signed_x[end] - signed_x[start])
                point_index[edge] = len(positions)
                positions.append((1 - weight) * points[start, 1:] + weight * points[end, 1:])
                sources.append(edge)
                weights.append(weight)
            polygon.append(point_index[edge])

        coordinates = np.array([positions[index] for index in polygon])
        offsets = coordinates - coordinates.mean(axis=0)
        order = np.argsort(np.arctan2(offsets[:, 1], offsets[:, 0]))
        ordered = [polygon[index] for index in order]
        for middle, end in zip(ordered[1:-1], ordered[2:]):
            triangle = (ordered[0], middle, end)
            key = tuple(sorted(triangle))
            if key not in seen:
                seen.add(key)
                triangles.append(triangle)

    if not triangles:
        raise ValueError("No intersecting tetrahedra at the center plane.")
    return Section(np.array(positions), np.array(triangles), np.array(sources), np.array(weights))


def master_centers(path: Path, expected_count: int) -> np.ndarray:
    """Recover the array centers from the flat tip caps in the master surface."""
    master = meshio.read(path)
    triangles = master.cells_dict["triangle"]
    z = master.points[:, 2]
    cap_faces = triangles[np.all(np.abs(z[triangles] - z.max()) < 1e-5, axis=1)]
    cap_nodes, remapped = np.unique(cap_faces, return_inverse=True)
    cap_triangles = remapped.reshape(-1, 3)
    edges, counts = np.unique(
        np.sort(cap_triangles[:, ((0, 1), (1, 2), (2, 0))].reshape(-1, 2), axis=1),
        axis=0,
        return_counts=True,
    )
    graph = coo_matrix(
        (np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(cap_nodes), len(cap_nodes))
    )
    count, labels = connected_components(graph, directed=False)
    if count != expected_count:
        raise ValueError(f"Expected {expected_count} tip caps in the master surface, found {count}.")

    boundary = np.unique(edges[counts == 1])
    centers = []
    for index in range(count):
        rim = master.points[cap_nodes[boundary[labels[boundary] == index]], :2].astype(float)
        origin = rim.mean(axis=0)
        shifted = rim - origin
        fit, _, rank, _ = np.linalg.lstsq(
            np.column_stack((2 * shifted, np.ones(len(shifted)))), np.square(shifted).sum(axis=1), rcond=None
        )
        if rank != 3:
            raise ValueError("A tip cap does not have enough distinct points to recover its center.")
        centers.append((origin + fit[:2]).tolist())
    return np.array(sorted(centers, key=lambda center: (round(center[1], 3), center[0])))


def build_data(directory: Path) -> dict:
    series = ET.parse(directory / "simulation.pvd").findall("./Collection/DataSet")
    geometry = json.loads((directory / "run.json").read_text(encoding="utf-8"))["geometry"]
    with (directory / "metrics.csv").open(encoding="utf-8", newline="") as stream:
        metrics = list(csv.DictReader(stream))
    if not series or len(series) != len(metrics):
        raise ValueError("The PVD time series and metrics CSV have different frame counts or are empty.")

    initial = meshio.read(directory / series[0].attrib["file"])
    points = initial.points
    tets = initial.cells_dict["tetra"]
    surface_nodes, faces, owners = exterior(points, tets)
    section = center_section(points, tets)
    centers = master_centers(directory / "master.stl", geometry["post_count_in_master"])

    frames = []
    for number, (dataset, row) in enumerate(zip(series, metrics, strict=True)):
        time = float(dataset.attrib["timestep"])
        if not np.isclose(time, float(row["time_s"]), rtol=1e-10, atol=1e-12):
            raise ValueError(f"Frame {number} has inconsistent times in the PVD and metrics CSV.")
        if frames and time <= frames[-1]["time"]:
            raise ValueError("Simulation frame times must be increasing.")

        frame = initial if number == 0 else meshio.read(directory / dataset.attrib["file"])
        if not (np.array_equal(frame.points, points) and np.array_equal(frame.cells_dict["tetra"], tets)):
            raise ValueError(f"The reference mesh changes at frame {number}.")
        displacement = frame.point_data["displacement_um"]
        hydration = frame.point_data["hydration_fraction"]
        cell_data = frame.cell_data_dict
        stress = cell_data["von_mises_kpa"]["tetra"]
        axial_stress = cell_data.get("axial_stress_kpa", {}).get("tetra")
        if (
            displacement.shape != (len(points), 3)
            or hydration.shape != (len(points),)
            or stress.shape != (len(tets),)
            or (axial_stress is not None and axial_stress.shape != stress.shape)
        ):
            raise ValueError(f"Frame {number} contains incompatible field dimensions.")

        frames.append({
            "time": time,
            "meanHydration": float(row["mean_hydration_fraction"]),
            "peakStress": float(row["peak_von_mises_kpa"]),
            "maxDisplacement": float(row["max_displacement_um"]),
            "tipForce": float(row["tip_compression_reaction_n"]),
            "displacement": displacement[surface_nodes].round(6).tolist(),
            "stress": stress[owners].round(6).tolist(),
            "axialStress": None if axial_stress is None else axial_stress[owners].round(6).tolist(),
            "minAxialStress": None if axial_stress is None else float(axial_stress.min()),
            "maxAxialStress": None if axial_stress is None else float(axial_stress.max()),
            "hydration": section.interpolate(hydration).round(6).tolist(),
        })

    return {
        "points": points[surface_nodes].round(5).tolist(),
        "faces": faces.tolist(),
        "section": {"points": section.points.round(5).tolist(), "faces": section.faces.tolist()},
        "arrayCenters": centers.round(3).tolist(),
        "geometry": geometry,
        "frames": frames,
    }


def write_viewer(directory: Path, template: Path) -> Path:
    marker = "__SIMULATION_JSON__"
    html = template.read_text(encoding="utf-8")
    if html.count(marker) != 1:
        raise ValueError(f"Viewer template must have exactly one {marker} marker.")
    data = json.dumps(build_data(directory), separators=(",", ":"), allow_nan=False)
    data = data.replace("<", "\\u003c")
    destination = directory / "viewer.html"
    with TemporaryDirectory(dir=directory, prefix=".viewer-") as temporary:
        pending = Path(temporary) / destination.name
        pending.write_text(html.replace(marker, data), encoding="utf-8")
        pending.replace(destination)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_directory", nargs="?", type=Path, default=PROJECT_DIR / "results")
    args = parser.parse_args()
    print(write_viewer(args.results_directory.resolve(), PROJECT_DIR / "viewer.html"))


if __name__ == "__main__":
    main()
