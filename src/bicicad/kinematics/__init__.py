"""Módulo de cinemática 2D para suspensão e geometria de quadros.

Adaptado do projeto bike-kinematics (MIT License, Manfred Rosenberger-style independent work).
Original: /home/dionarley/Documentos/bike-kinematics/solver.py
"""

from .solver import Mechanism, analyze, dynamic_fork, instant_centers

__all__ = ["Mechanism", "analyze", "dynamic_fork", "instant_centers"]
