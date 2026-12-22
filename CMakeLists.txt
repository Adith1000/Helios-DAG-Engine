cmake_minimum_required(VERSION 3.15)
project(helios_dag CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Project headers (task.hpp, parser.hpp, scheduler.hpp, tracer.hpp,
# metrics.hpp, thread_pool.hpp, httplib.h, and optionally zmq.hpp).
include_directories(${CMAKE_SOURCE_DIR}/include)

find_package(PkgConfig REQUIRED)
pkg_check_modules(ZeroMQ REQUIRED IMPORTED_TARGET libzmq)
find_package(nlohmann_json 3 REQUIRED)
find_package(Threads REQUIRED)

# --- The Master Node ---
add_executable(master_node
    src/main.cpp
    src/parser.cpp
    src/scheduler.cpp
    src/tracer.cpp
    src/metrics.cpp
)
target_link_libraries(master_node PRIVATE
    PkgConfig::ZeroMQ
    nlohmann_json::nlohmann_json
    Threads::Threads
)

# --- The Worker Node ---
add_executable(worker_node src/worker.cpp)
target_link_libraries(worker_node PRIVATE
    PkgConfig::ZeroMQ
    nlohmann_json::nlohmann_json
    Threads::Threads
)