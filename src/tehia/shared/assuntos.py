"""Assuntos públicos de um desafio. A lista é fechada."""

from enum import StrEnum


class Topic(StrEnum):
    STUDY = "estudos"
    READING = "leitura"
    LANGUAGES = "idiomas"
    PROJECT = "projeto"
    CREATION = "criacao"
