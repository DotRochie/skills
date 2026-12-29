# Pantry file format

Each item in the pantry file is exactly a name and a quantity. The label printer reads the same file and rejects any item with another key, so `save` writes those two keys and nothing else.
