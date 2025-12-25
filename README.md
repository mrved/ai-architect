# Jules: The Event-Driven Architect

Jules is an AI-powered architecture visualization and simulation tool. It allows users to prompt for a system design (e.g., "Ride Sharing App"), visualizes it as a graph, and simulates traffic and failures using a discrete-event physics engine (SimPy).

## Architecture

*   **Frontend**: Next.js (App Router), React Flow, Tailwind CSS.
*   **Backend**: FastAPI, Pydantic, SimPy (Simulation), Celery (Async Tasks), Redis (Queue & PubSub).

## Prerequisites

*   Node.js (v18+)
*   Python (v3.10+)
*   Redis

## Setup

1.  **Clone the repository** (if not already).

2.  **Start Redis**:
    ```bash
    redis-server
    ```

3.  **Backend Setup**:
    ```bash
    cd backend
    pip install -r requirements.txt
    
    # Start the API
    python -m uvicorn app.main:app --reload --port 8000 &
    
    # Start the Celery Worker
    celery -A app.celery_app worker --loglevel=info &
    ```

4.  **Frontend Setup**:
    ```bash
    cd frontend
    npm install
    npm run dev
    ```

5.  **Usage**:
    *   Open `http://localhost:3000`.
    *   Type "Start a ride-sharing app" in the prompt.
    *   Click the **Send** button.
    *   Review the "Ghost" architecture.
    *   Click **Approve Plan** to commit the nodes and start simulation.
    *   Adjust the **Chaos Level** slider to see how the system handles load/failures.
    *   Watch for "Jules" intervention suggestions (e.g., "Add Cache").

## Features

*   **Ghost Nodes**: Proposed architectures are rendered with dashed lines before commitment.
*   **Physics Simulation**: Real-time traffic simulation using SimPy.
*   **Live Updates**: WebSockets push simulation metrics (latency, health) to the UI.
*   **Interventions**: The system suggests architectural improvements based on simulation results.
*   **Chaos Engineering**: Inject failures using the Chaos Slider.
