import pytest

from build_database import categorie_cubf


@pytest.mark.parametrize("code, attendu", [
    ("1000", "Résidentiel"),
    ("2819", "Industriel"),
    ("3999", "Industriel"),
    ("4611", "Transports et services publics"),
    ("5010", "Commercial"),
    ("6000", "Services"),
    ("7000", "Culture et loisirs"),
    ("8132", "Agriculture, forêt et ressources"),
    ("9100", "Terrains vacants et autres"),
    (None, "Inconnu"),
    ("", "Inconnu"),
])
def test_categorie_cubf(code, attendu):
    assert categorie_cubf(code) == attendu
