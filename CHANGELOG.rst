lib_random change log
=====================

UNRELEASED
----------

  * ADDED: Tests: a pseudo-random generator test on the simulator, and an
    SP 800-90B entropy assessment of the ring oscillator bits on hardware
    (#10)
  * FIXED: random_get_random_number() repeated after 33 numbers: the CRC
    polynomial and data operands were swapped (#33)

1.3.1
-----

  * FIXED: Compiler warnings with -Wconversion compiler flag.

1.3.0
-----

  * FIXED: HW-based random number generation for xs2 and xs3 devices
  * ADDED: Ring oscillator bit generation API

1.2.0
-----

  * CHANGED: Documentation improvements
  * ADDED:   Example application demonstrating basic usage
  * ADDED:   Support for XCommon CMake

1.1.0
-----

  * CHANGED: Use XMOS Public Licence Version 1

1.0.0
-----

  * First release

