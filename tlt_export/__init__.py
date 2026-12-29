"""Standalone Boolean exporter for the two-branch head (paper Eq. 12).

Standard library only; imports nothing from the training code (package `tlt`),
nor torch or numpy. Input: slot weights and hard 0/1 facts. Output: the program
in readable form, each query's answer set, and a witness path per answer.
"""
