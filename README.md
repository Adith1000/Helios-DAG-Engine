# Helios

Helios runs a graph of dependent tasks across several worker processes. You describe the tasks in a JSON file. A master works out the order and hands out whatever is ready, highest priority first, and the workers run the scripts.

It is written in C++17 on ZeroMQ. I built it to learn how schedulers deal with ordering, dead workers and shipping code to machines that don't have it. [hxast](https://github.com/Adith1000/hxast) uses its scheduler to index git repositories.

## How it works

```
            tasks (5555)            ┌──────────┐
┌────────┐ ───────────────────────▶ │ worker 1 │
│ master │ ◀─────────────────────── │ worker 2 │
└────────┘  results (5556)          │   ...    │
            heartbeats (5557)       └──────────┘
            script requests (5558)
```

- **Ordering.** Kahn's algorithm with a priority queue. A task is sent out once everything it depends on has finished.
- **Cycles.** Before a run, a depth-first search looks for dependency cycles. Tasks in a cycle are removed and printed, and the rest of the graph still runs.
- **Dead workers.** Workers send heartbeats. After 5 seconds of silence, the master drops the worker and queues its task again.
- **Scripts.** Workers don't need your code beforehand. They fetch each script from the master, and Python tasks get their own virtual environment with the packages they list. Script names that point outside the scripts folder are refused.
- **Metrics.** `http://localhost:8080/metrics` shows completed tasks and active workers in Prometheus format.

## Build

You need CMake, a C++17 compiler, ZeroMQ with its C++ header, and nlohmann-json.

```bash
brew install cmake pkg-config zeromq cppzmq nlohmann-json   # macOS
cmake -S . -B build
cmake --build build -j
```

## Try it

Make two small scripts and a graph that connects them:

```bash
mkdir -p /tmp/hello
echo 'print("first")'  > /tmp/hello/a.py
echo 'print("second")' > /tmp/hello/b.py
cat > /tmp/hello/tasks.json <<'JSON'
[
  {"id": "a", "priority": 1, "runtime": "python3", "script_name": "a.py"},
  {"id": "b", "priority": 1, "runtime": "python3", "script_name": "b.py", "deps": ["a"]}
]
JSON
```

Start the master, then a worker in another terminal. The master waits 3 seconds for workers to connect.

```bash
SCRIPTS_DIR=/tmp/hello ./build/master_node /tmp/hello/tasks.json
MASTER_IP=127.0.0.1 ./build/worker_node
```

Workers keep running after the graph finishes. Stop them with Ctrl-C.

## The sample workflow

`tasks.json` is a longer example that makes a short narrated video: it writes the scenes, finds reference images, generates audio, stills and clips, then renders them together. It runs in Docker:

```bash
docker compose up --build --scale worker=3
```

It uses ElevenLabs, Hugging Face and Runway if you put `ELEVENLABS_API_KEY`, `FLUX_API_KEY` (a Hugging Face token) and `RUNWAYML_API_KEY` in a `.env` file. Without keys, those steps fall back to a free voice and stock pictures and clips.

## Scheduling overhead

`generate_dag.py` writes a random graph of 10,000 tasks over `tasks.json`. Those tasks have no script, so workers report each one as failed straight away, and the run measures only scheduling and messaging. With four workers on my Mac it takes about 0.9 seconds.

## Limits

- If a task fails, the master logs it and still runs the tasks that depend on it.
- There is one master, and it keeps its state in memory. If it stops, the run is lost.
- Nothing is encrypted or authenticated, so keep it on a network you trust.
