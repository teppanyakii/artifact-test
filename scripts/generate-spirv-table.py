import argparse
import os
import shutil

import env
from utils import Utils


data = [
    { "name": "histogram", "grid": [2, 2], "bound": 2 },
    { "name": "histogram-lc2gb-1", "grid": [2, 2], "bound": 2 },
    { "name": "histogram-lc2gb-2", "grid": [2, 2], "bound": 2 },

    { "name": "compact-features", "grid": [2, 2], "bound": 2 },
    { "name": "compact-features-lc2gb", "grid": [2, 2], "bound": 2 },

    { "name": "ticketlock", "grid": [2, 3], "bound": 1 },
    { "name": "ticketlock-acq2rx", "grid": [4, 2], "bound": 1 },
    { "name": "ticketlock-rel2rx", "grid": [4, 2], "bound": 1 },
    { "name": "ticketlock-dv2wg", "grid": [4, 1], "bound": 4 },
    { "name": "ticketlock-dv2wg", "grid": [4, 2], "bound": 1 },

    { "name": "ttaslock", "grid": [2, 2], "bound": 4 },
    { "name": "ttaslock-acq2rx", "grid": [4, 2], "bound": 1 },
    { "name": "ttaslock-rel2rx", "grid": [4, 2], "bound": 1 },
    { "name": "ttaslock-dv2wg", "grid": [4, 1], "bound": 4 },

    { "name": "xf-barrier", "grid": [3, 3], "bound": 10 },
    { "name": "xf-barrier-acq2rx-1", "grid": [2, 2], "bound": 9 },
    { "name": "xf-barrier-acq2rx-2", "grid": [2, 2], "bound": 9 },
    { "name": "xf-barrier-rel2rx-1", "grid": [2, 2], "bound": 9 },
    { "name": "xf-barrier-rel2rx-2", "grid": [2, 2], "bound": 9 },
]


def get_template_filename(entry):
    return os.path.join(env.TEMPLATES_DIR, entry["name"] + ".spvasm")


def get_benchmark_filename(entry):
    return os.path.join(env.BENCHMARKS_DIR, "spirv",
        entry["name"] + "-" + str(entry["grid"][0] * entry["grid"][1]) + ".spvasm")


def format_result(result):
    if result == "PASS":
        return "\\cmark"
    if result == "FAIL":
        return "\\xmark"
    if result == "UNKNOWN":
        return "\\textbf{?}"
    raise ValueError(f"Invalid verification result: {result}")


def generate_benchmarks():
    base_out = os.path.join(env.BENCHMARKS_DIR, "spirv")
    backends = ["opencl", "vulkan"]

    # Ensure base and backend folders exist
    os.makedirs(base_out, exist_ok=True)
    for b in backends:
        os.makedirs(os.path.join(base_out, b), exist_ok=True)

    for entry in data:
        threads = entry["grid"][0] * entry["grid"][1]
        header = f"; @Config: {entry['grid'][0]}, 1, {entry['grid'][1]}\n"

        for backend in backends:
            tmpl = os.path.join(env.TEMPLATES_DIR, backend, entry["name"] + ".spvasm")
            if not os.path.exists(tmpl):
                continue

            out_path = os.path.join(base_out, backend, f"{entry['name']}-{threads}.spvasm")
            with open(tmpl, "r") as f_src, open(out_path, "w") as f_dst:
                f_dst.write(header)
                f_dst.write(f_src.read())


def run_benchmarks():
    headers = [
        "Program", "Grid", "Threads", "Events",
        "Result-opencl", "Result-opencl-ma",
        "Result-vulkan","Time-opencl",
        "Time-opencl-ma", "Time-vulkan"
    ]
    table = [headers]

    class _Dummy:
        pass

    def _time_str(t):
        if t is None:
            return ""
        time_s = t / 1000.0
        return f"{round(time_s, 1):.1f}"

    for entry in data:
        threads = entry["grid"][0] * entry["grid"][1]
        filename = f"{entry['name']}-{threads}.spvasm"

        path_opencl = os.path.join(env.BENCHMARKS_DIR, "spirv", "opencl", filename)
        path_opencl_ma = path_opencl
        path_vulkan = os.path.join(env.BENCHMARKS_DIR, "spirv", "vulkan", filename)

        # run or fallback dummy result if file missing
        if os.path.exists(path_opencl):
            res_opencl = Utils.run_dartagnan_test(path_opencl, "opencl", "program_spec", "opencl", bound=entry["bound"])
        else:
            d = _Dummy(); d.result = "UNKNOWN"; d.time = None; d.events = 0; res_opencl = d

        if os.path.exists(path_opencl_ma):
            res_opencl_ma = Utils.run_dartagnan_test(path_opencl_ma, "opencl-ma", "program_spec", "opencl", bound=entry["bound"])
        else:
            d = _Dummy(); d.result = "UNKNOWN"; d.time = None; d.events = 0; res_opencl_ma = d

        if os.path.exists(path_vulkan):
            res_vulkan = Utils.run_dartagnan_test(path_vulkan, "vulkan", "program_spec", "vulkan", bound=entry["bound"])
        else:
            d = _Dummy(); d.result = "UNKNOWN"; d.time = None; d.events = 0; res_vulkan = d

        event_count = res_opencl.events if getattr(res_opencl, "events", None) is not None else 0

        print("Total time (opencl): " + _time_str(res_opencl.time))
        print("Total time (opencl-ma): " + _time_str(res_opencl_ma.time))
        print("Total time (vulkan): " + _time_str(res_vulkan.time))
        print("Events: " + str(event_count))

        table.append([
            entry['name'],
            f"{entry['grid'][0]}.{entry['grid'][1]}",
            str(threads),
            event_count,
            format_result(res_opencl.result),
            format_result(res_opencl_ma.result),
            format_result(res_vulkan.result),
            _time_str(res_opencl.time),
            _time_str(res_opencl_ma.time),
            _time_str(res_vulkan.time)
        ])

    Utils.print_table("sync-benchmarks.csv", table)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", dest="generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        generate_benchmarks()
    else:
        run_benchmarks()


if __name__ == "__main__":
    main()
