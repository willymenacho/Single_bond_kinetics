"""Código definitivo del reto 2.11: contratos, harness con score.py y entrega.

Módulos:
    data        acceso a public/ (películas, condiciones, verdades)
    interfaces  contratos abstractos y el Pipeline que los compone
    dummy       implementación constante (punto de partida TDD)
    preprocess  DiffusionPreprocessor: rasgos v2 por posición
    viz_preprocess  animación crudo vs preprocesado
    pipelines   registro de pipelines por nombre
    harness     evaluación LOOV con el score.py oficial y umbrales
    submission  escritura de la entrega final
"""
