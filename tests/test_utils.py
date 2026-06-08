from research_roadmap.utils import extract_first_json_object


def test_extract_first_json_object():
    text = 'prefix {"a": 1, "b": {"c": 2}} suffix'
    value = extract_first_json_object(text)
    assert value["a"] == 1
    assert value["b"]["c"] == 2
