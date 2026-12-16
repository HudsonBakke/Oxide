"""Exercise Python-only native buffers and compiled kernels."""
import unittest

import oxide


@oxide.native
def scale_add(output, left, right, scale):
    for i in range(len(output)):
        output[i] = left[i] * scale + right[i]


@oxide.native
def forced(output, source):
    for i in oxide.parallel(range(len(output))):
        output[i] = source[i] * 2.0


@oxide.native
def unsafe_index(output, source):
    for i in range(len(output)):
        output[i] = source[i + 1]


class NativeTests(unittest.TestCase):
    def test_compiled_buffer_kernel(self):
        output = oxide.Buffer(float, 4096)
        left = oxide.Buffer(float, 4096, (float(i) for i in range(4096)))
        right = oxide.Buffer(float, 4096, (1.0 for _ in range(4096)))
        scale_add(output, left, right, 0.5)
        self.assertEqual(output[0], 1.0)
        self.assertEqual(output[100], 51.0)
        self.assertEqual(output[4095], 2048.5)

    def test_explicit_parallel_loop(self):
        source = oxide.Buffer(float, 8, range(8))
        output = oxide.Buffer(float, 8)
        forced(output, source)
        self.assertEqual(list(output), [float(i * 2) for i in range(8)])

    def test_rejects_unproven_indexing_with_source_line(self):
        with self.assertRaisesRegex(oxide.NativeCompileError, "current loop index"):
            unsafe_index(oxide.Buffer(float, 2), oxide.Buffer(float, 2))

    def test_buffer_validation(self):
        with self.assertRaises(TypeError): oxide.Buffer(int, 4)
        with self.assertRaises(ValueError): oxide.Buffer(float, -1)
        with self.assertRaises(ValueError): oxide.Buffer(float, 2, [1.0])


if __name__ == "__main__":
    unittest.main()
