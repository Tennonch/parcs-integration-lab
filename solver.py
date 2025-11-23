# -*- coding: utf-8 -*-
from Pyro4 import expose
import math

class Solver:
    def __init__(self, workers=None, input_file_name=None, output_file_name=None):
        self.input_file_name = input_file_name
        self.output_file_name = output_file_name
        self.workers = workers

    def solve(self):
        # 1. Safety check: Are there any workers?
        if self.workers is None or len(self.workers) == 0:
            self.write_output("CRITICAL ERROR: No workers connected. Check Nodes tab.")
            return

        # 2. Read input
        try:
            (a, b, n) = self.read_input()
        except Exception as e:
            self.write_output("INPUT ERROR: Check input.txt format. Must be 3 numbers.\nDetails: " + str(e))
            return

        # 3. Prepare tasks
        h = (b - a) / n
        k = len(self.workers)
        print("Master: Starting job with %d workers" % k)

        steps_per_worker = n // k
        mapped = []

        # 4. Map (Distribute tasks)
        for i in range(k):
            start = i * steps_per_worker
            # Last worker takes the remainder
            end = n if i == k - 1 else (i + 1) * steps_per_worker
            
            print("Master: Sending task %d to worker %d" % (i, i))
            # Send data as strings to be safe
            mapped.append(self.workers[i].mymap([str(a), str(h), str(start), str(end)]))

        # 5. Reduce (Collect results)
        result = self.myreduce(mapped)
        self.write_output("Result: " + str(result))
        print("Master: Job finished")

    @staticmethod
    @expose
    def mymap(args):
        # This code runs on the WORKER
        try:
            a = float(args[0])
            h = float(args[1])
            start = int(args[2])
            end = int(args[3])
            res = 0.0
            
            # Universal range for Python 2 and 3 compatibility
            # If xrange exists (Python 2), use it. If not, use range.
            range_func = xrange if 'xrange' in globals() else range

            # Heavy calculation loop
            for i in range_func(start, end):
                x = a + i * h + h / 2.0
                # Math load
                res += math.sin(x) * math.cos(x)
            
            return res * h
            
        except Exception as e:
            # If worker fails, return error as text instead of crashing
            return "WORKER_ERROR: " + str(e)

    @staticmethod
    @expose
    def myreduce(mapped):
        total = 0.0
        for f in mapped:
            val = f.value
            # Check if one of the workers returned an error string
            if isinstance(val, str) or isinstance(val, unicode):
                if "ERROR" in str(val):
                    return str(val) # Stop and return the error
            total += float(val)
        return total

    def read_input(self):
        with open(self.input_file_name, 'r') as f:
            lines = f.readlines()
            # Remove empty lines just in case
            lines = [l for l in lines if l.strip()]
            return float(lines[0]), float(lines[1]), int(lines[2])

    def write_output(self, text):
        with open(self.output_file_name, 'w') as f:
            f.write(str(text))