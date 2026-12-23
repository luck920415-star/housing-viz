from pipeline import config


def test_project_root_is_repo_root():
    assert (config.PROJECT_ROOT / "pyproject.toml").is_file()


def test_module_cities_are_defined():
    for city_key in config.VACANCY_CITIES + config.LVR_CITIES:
        assert city_key in config.CITIES


def test_lvr_codes_are_unique():
    codes = [city.lvr_code for city in config.CITIES.values()]
    assert len(codes) == len(set(codes))
