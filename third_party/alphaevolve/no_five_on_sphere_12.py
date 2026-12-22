#@title Data, verification and visualization

import numpy as np
import itertools
import plotly.graph_objects as go

# --- Data for the two 3D constructions ---

# Construction for the 7x7x7 grid
construction_n_7_7_7 = [
    (5, 2, 0), (1, 2, 6), (6, 0, 6), (0, 0, 2), (5, 6, 3), (5, 6, 5),
    (1, 6, 6), (0, 1, 6), (1, 4, 4), (1, 3, 2), (4, 3, 1), (3, 5, 4),
    (3, 0, 5), (0, 5, 0), (6, 1, 5), (4, 2, 1), (4, 1, 5), (4, 0, 0),
    (6, 5, 0), (2, 6, 1), (6, 5, 2)
]

# Construction for the 8x8x8 grid
construction_n_8_8_8 = [
    (7, 7, 5), (3, 7, 7), (1, 2, 0), (5, 0, 4), (0, 5, 0), (0, 6, 7),
    (4, 2, 2), (6, 1, 0), (7, 6, 1), (0, 0, 7), (2, 4, 6), (4, 6, 5),
    (1, 7, 1), (5, 4, 7), (7, 1, 0), (7, 3, 5), (1, 7, 2), (6, 0, 3),
    (1, 2, 4), (2, 3, 3), (6, 6, 2), (2, 5, 2), (0, 1, 5)
]

# Construction for the 9x9x9 grid
construction_n_9_9_9 = [
    (3, 6, 8), (7, 1, 8), (1, 8, 0), (0, 2, 1), (0, 0, 1), (0, 1, 7),
    (7, 0, 5), (1, 3, 3), (1, 3, 7), (8, 6, 0), (6, 1, 2), (6, 3, 6),
    (7, 7, 0), (8, 5, 8), (2, 0, 8), (8, 3, 1), (4, 8, 7), (5, 4, 6),
    (5, 7, 2), (5, 2, 3), (1, 7, 4), (2, 1, 7), (0, 8, 6), (2, 2, 4),
    (3, 2, 0), (7, 8, 5)
]

# Construction for the 10x10x10 grid
construction_n_10_10_10 = [
    (8, 1, 0), (1, 5, 6), (9, 8, 6), (4, 6, 1), (8, 0, 9), (0, 1, 9),
    (0, 7, 4), (3, 0, 8), (9, 7, 0), (1, 7, 7), (1, 4, 9), (4, 5, 3),
    (5, 1, 7), (7, 4, 5), (7, 6, 1), (2, 1, 2), (9, 4, 8), (9, 5, 5),
    (3, 8, 1), (5, 8, 3), (7, 0, 2), (2, 2, 8), (2, 3, 2), (5, 7, 6),
    (0, 9, 0), (0, 2, 0), (8, 9, 1), (4, 9, 9)
]

# Construction for the 11x11x11 grid
construction_n_11_11_11 = [
    (5, 2, 2), (1, 2, 9), (5, 7, 3), (9, 7, 10), (3, 8, 0), (0, 3, 2),
    (2, 7, 9), (7, 5, 1), (8, 2, 6), (5, 9, 7), (7, 1, 0), (2, 9, 9),
    (1, 0, 2), (10, 5, 8), (8, 9, 8), (10, 10, 6), (10, 0, 9), (6, 1, 8),
    (10, 4, 1), (1, 10, 4), (9, 0, 1), (9, 8, 5), (0, 1, 3), (9, 9, 0),
    (0, 8, 1), (4, 3, 7), (7, 5, 7), (8, 2, 10), (0, 10, 0), (2, 10, 10),
     (1, 6, 6)
]

# Construction for the 12x12x12 grid
construction_n_12_12_12 = [
    (5, 9, 10), (10, 5, 8), (11, 11, 2), (0, 2, 10), (4, 9, 0), (3, 8, 9),
    (6, 10, 6), (3, 1, 11), (1, 4, 6), (8, 8, 2), (8, 7, 6), (0, 10, 0),
    (4, 2, 1), (1, 10, 7), (10, 11, 7), (4, 3, 7), (9, 0, 9), (10, 6, 0),
    (4, 3, 5), (7, 2, 0), (2, 0, 11), (0, 5, 1), (9, 9, 8), (0, 9, 2),
    (11, 1, 1), (9, 6, 10), (7, 1, 2), (1, 2, 5), (7, 3, 10), (11, 7, 11),
     (1, 11, 9), (8, 0, 11), (11, 0, 3)
]




# --- Verification Function (unchanged) ---

def verify_3d_construction(points):
    """
    Verifies that no five points in the set are co-spherical or co-planar.
    """
    print("Starting verification...")
    # To check a new point, we only need to check combinations of 4 existing points plus the new one.
    # This is much faster than re-checking the whole set every time.
    for five_points in itertools.combinations(points, 5):
        matrix = np.zeros((5, 5), dtype=np.float64)
        for i, p in enumerate(five_points):
            matrix[i, 0] = p[0]
            matrix[i, 1] = p[1]
            matrix[i, 2] = p[2]
            matrix[i, 3] = p[0]**2 + p[1]**2 + p[2]**2
            matrix[i, 4] = 1
        det = np.linalg.det(matrix)
        if np.isclose(det, 0):
            print(f"Verification FAILED: Found 5 co-spherical/co-planar points: {five_points}")
            return False
    return True

# --- NEW Plotly Visualization Function ---

def visualize_3d_points_plotly(points, grid_size, title):
    """Visualizes a 3D set of points as an interactive Plotly plot."""
    if not points:
        print("Point list is empty. Nothing to plot.")
        return

    # Unzip the list of points into x, y, and z coordinates
    x_coords, y_coords, z_coords = zip(*points)

    # Create the figure and add the 3D scatter plot trace
    fig = go.Figure(data=[go.Scatter3d(
        x=x_coords,
        y=y_coords,
        z=z_coords,
        mode='markers',
        marker=dict(
            size=6,
            color='blue',
            opacity=0.8
        )
    )])

    # Configure the plot layout
    fig.update_layout(
        title=title,
        scene=dict(
            xaxis_title='X Axis',
            yaxis_title='Y Axis',
            zaxis_title='Z Axis',
            xaxis=dict(range=[0, grid_size-1]), # Set axis range
            yaxis=dict(range=[0, grid_size-1]),
            zaxis=dict(range=[0, grid_size-1]),
            aspectmode='cube'  # Ensures the grid looks like a cube
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    fig.show()
    print(f"Interactive Plotly visualization for '{title}' is ready.")


# --- Main Execution Block ---

if __name__ == '__main__':
    # --- Process the 7x7x7 construction ---
    print("--- Analyzing construction_n_7_7_7 ---")
    num_points_7 = len(construction_n_7_7_7)
    print(f"Number of points: {num_points_7}")
    is_valid_7 = verify_3d_construction(construction_n_7_7_7)
    print(f"Verification result: {'Success' if is_valid_7 else 'Failed'}")
    if is_valid_7:
        title_7 = f'Plotly Plot of {num_points_7} Points on an 7x7x7 Grid'
        visualize_3d_points_plotly(construction_n_7_7_7, 7, title_7)

    print("\n" + "="*50 + "\n")

    # --- Process the 8x8x8 construction ---
    print("--- Analyzing construction_n_8_8_8 ---")
    num_points_8 = len(construction_n_8_8_8)
    print(f"Number of points: {num_points_8}")
    is_valid_8 = verify_3d_construction(construction_n_8_8_8)
    print(f"Verification result: {'Success' if is_valid_8 else 'Failed'}")
    if is_valid_8:
        title_8 = f'Plotly Plot of {num_points_8} Points on an 8x8x8 Grid'
        visualize_3d_points_plotly(construction_n_8_8_8, 8, title_8)

    print("\n" + "="*50 + "\n")

    # --- Process the 9x9x9 construction ---
    print("--- Analyzing construction_n_9_9_9 ---")
    num_points_9 = len(construction_n_9_9_9)
    print(f"Number of points: {num_points_9}")
    is_valid_9 = verify_3d_construction(construction_n_9_9_9)
    print(f"Verification result: {'Success' if is_valid_9 else 'Failed'}")
    if is_valid_9:
        title_9 = f'Plotly Plot of {num_points_9} Points on a 9x9x9 Grid'
        visualize_3d_points_plotly(construction_n_9_9_9, 9, title_9)

    print("\n" + "="*50 + "\n")

    # --- Process the 10x10x10 construction ---
    print("--- Analyzing construction_n_10_10_10 ---")
    num_points_10 = len(construction_n_10_10_10)
    print(f"Number of points: {num_points_10}")
    is_valid_10 = verify_3d_construction(construction_n_10_10_10)
    print(f"Verification result: {'Success' if is_valid_10 else 'Failed'}")
    if is_valid_10:
        title_10 = f'Plotly Plot of {num_points_10} Points on a 10x10x10 Grid'
        visualize_3d_points_plotly(construction_n_10_10_10, 10, title_10)

    # --- Process the 11x11x11 construction ---
    print("--- Analyzing construction_n_11_11_11 ---")
    num_points_11 = len(construction_n_11_11_11)
    print(f"Number of points: {num_points_11}")
    is_valid_11 = verify_3d_construction(construction_n_11_11_11)
    print(f"Verification result: {'Success' if is_valid_11 else 'Failed'}")
    if is_valid_11:
        title_11 = f'Plotly Plot of {num_points_11} Points on a 11x11x11 Grid'
        visualize_3d_points_plotly(construction_n_11_11_11, 11, title_11)

    # --- Process the 12x12x12 construction ---
    print("--- Analyzing construction_n_12_12_12 ---")
    num_points_12 = len(construction_n_12_12_12)
    print(f"Number of points: {num_points_12}")
    is_valid_12 = verify_3d_construction(construction_n_12_12_12)
    print(f"Verification result: {'Success' if is_valid_12 else 'Failed'}")
    if is_valid_12:
        title_12 = f'Plotly Plot of {num_points_12} Points on a 12x12x12 Grid'
        visualize_3d_points_plotly(construction_n_12_12_12, 12, title_12)