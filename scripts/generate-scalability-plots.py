import argparse
import os
import matplotlib.pyplot as plt

import env
from utils import Utils


class LitmusGenerator:
    def __init__(self, limit, benchmark_dir="litmus"):
        self.path = os.path.join(env.BENCHMARKS_DIR, benchmark_dir)
        self.limit = limit

    def generate(self):
        os.makedirs(os.path.join(self.path, "SB-RMW"), exist_ok=True)
        for threads in range(2, self.limit, 1):
            with open(self.make_path("SB-RMW", threads), "w") as f:
                f.write(self.generate_sb_rmw(threads))

    def make_path(self, pattern, threads):
        return os.path.join(self.path, pattern, f"{pattern}-{threads}.litmus")

    def generate_header(self, pattern, threads, vars=None):
        raise NotImplementedError

    def wrap_thread(self, thread_id, parameters, parts):
        raise NotImplementedError

    def generate_scope_tree(self, threads=None):
        raise NotImplementedError

    def sb_rmw_helper(self, thread_id, threads):
        instruction_list = [f"atomic_store_explicit(x{thread_id}, 1, memory_order_release, memory_scope_device)"]
        instruction_list.append(f"atomic_fetch_add_explicit(x0, 1, memory_order_release, memory_scope_device)")
        load_target = (thread_id + 1) % threads
        instruction_list.append(f"int r{load_target} = atomic_load_explicit(x{load_target}, memory_order_acquire, memory_scope_device)")
        return instruction_list

    def generate_sb_rmw(self, threads):
        lines = self.generate_header("SB-RMW", threads)
        lines.append("")
        parameters = [i for i in range(threads)]
        for i in range(threads):
            lines += self.wrap_thread(i, parameters, self.sb_rmw_helper(i, threads))
        lines.append(self.generate_scope_tree(threads))
        lines.append("exists (" + " /\\ ".join(
            [f"{i}:r{i + 1} = 0" for i in range(threads - 1)]) + f" /\\ {threads - 1}:r0 = {threads + 1})")
        return "\n".join(lines)


class Dat3mGenerator(LitmusGenerator):
    def __init__(self, limit):
        super().__init__(limit, benchmark_dir="dat3m_litmus")

    def generate_header(self, pattern, threads, vars=None):
        lines = [f"OPENCL {pattern}-{threads}", "{"]
        lines = lines + (vars if vars is not None else [f"[x{i}]=0;" for i in range(threads)])
        lines.append("}")
        return lines

    def wrap_thread(self, thread_id, parameters, parts):
        parameters_str = ", ".join([f"global int* x{j}" for j in parameters])
        return [f"P{thread_id}@wg {thread_id}, dev 0 ({parameters_str}) {{"] + ["  " + i + ";" for i in parts] + ["}", ""]

    def generate_scope_tree(self, threads=None):
        return ""


class HerdGenerator(LitmusGenerator):
    def __init__(self, limit):
        super().__init__(limit, benchmark_dir="herd_litmus")

    def generate_header(self, pattern, threads, vars=None):
        lines = [f"OpenCL {pattern}-{threads}", "{"]
        lines = lines + (vars if vars is not None else [f" [x{i}]=0;" for i in range(threads)])
        lines.append("}")
        return lines

    def wrap_thread(self, thread_id, parameters, parts):
        parameters_str = ", ".join([f"global int* x{j}" for j in parameters])
        return [f"P{thread_id} ({parameters_str}) {{"] + ["  " + i + ";" for i in parts] + ["}", ""]

    def generate_scope_tree(self, threads=None):
        scope_tree_str = f"scopeTree\n(device{''.join([' (work_group P' + str(i) + ')' for i in range(threads)])})"
        return scope_tree_str


def print_table(pattern, thread_range, dat3m_ver, dat3m_total, herd_litmus):
    table = [["Threads", "Dartagnan-OCL (verification)", "Dartagnan-OCL (total)", "Herd"]]
    for threads in thread_range:
        ver = dat3m_ver.get(threads)
        tot = dat3m_total.get(threads)
        herd_res = herd_litmus.get(threads)
        table.append([threads, ver, tot, herd_res])
    Utils.print_table(f"{pattern}.csv", table)


def print_plot(pattern, thread_range, dat3m_ver, dat3m_total, herd_litmus):
    def series_xy(range_iter, data):
        xs, ys = [], []
        for t in range_iter:
            if t in data and data[t] is not None:
                xs.append(t)
                ys.append(data[t])
        return xs, ys

    x_ver, y_ver = series_xy(thread_range, dat3m_ver)
    x_tot, y_tot = series_xy(thread_range, dat3m_total)
    x_herd, y_herd = series_xy(thread_range, herd_litmus)

    plt.plot(x_ver, y_ver, '-o', label="Dartagnan-OCL (verification)")
    plt.plot(x_tot, y_tot, '-s', label="Dartagnan-OCL (total)")
    plt.plot(x_herd, y_herd, '-x', label="Herd")

    plt.xlabel("Threads")
    plt.ylabel("Time (ms)")
    plt.title(f"{pattern} Benchmarks")
    plt.legend()
    plt.yscale("log")
    plt.savefig(os.path.join(env.OUTPUT_DIR, f"{pattern}.png"))
    plt.clf()


def run_benchmarks(pattern, thread_range):
    dat3m_litmus_total = {}
    dat3m_litmus_verification = {}
    path = os.path.join(env.BENCHMARKS_DIR, "dat3m_litmus")
    for threads in thread_range:
        test = os.path.join(path, pattern, f"{pattern}-{threads}.litmus")
        result = Utils.run_dartagnan_test(test, "opencl", "program_spec", "opencl")
        print("Verification time: " + str(result.parsed_time))
        print("Total time: " + str(result.time))
        if result.time is None:
            break
        dat3m_litmus_verification[threads] = result.parsed_time
        dat3m_litmus_total[threads] = result.time

    herd_litmus = {}
    path = os.path.join(env.BENCHMARKS_DIR, "herd_litmus")
    for threads in thread_range:
        test = os.path.join(path, pattern, f"{pattern}-{threads}.litmus")
        result = Utils.run_herd_test(test)
        if result.time is None or result.err == "TIMEOUT_EXPIRED":
            break
        print("Total time: " + str(result.time))
        herd_litmus[threads] = result.time

    print_table(pattern, thread_range, dat3m_litmus_verification, dat3m_litmus_total, herd_litmus)
    print_plot(pattern, thread_range, dat3m_litmus_verification, dat3m_litmus_total, herd_litmus)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", dest="generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        Dat3mGenerator(11).generate()
        HerdGenerator(11).generate()
    else:
        run_benchmarks("SB-RMW", range(2, 11, 1))


if __name__ == "__main__":
    main()
