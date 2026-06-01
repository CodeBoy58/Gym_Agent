import os

def print_tree(root, prefix=""):
    items = sorted(os.listdir(root))
    for i, item in enumerate(items):
        path = os.path.join(root, item)
        is_last = (i == len(items) - 1)

        if is_last:
            connector = "└── "
            new_prefix = prefix + "    "
        else:
            connector = "├── "
            new_prefix = prefix + "│   "

        print(prefix + connector + item)

        if os.path.isdir(path):
            print_tree(path, new_prefix)


if __name__ == "__main__":
    root_dir = os.getcwd()
    print(os.path.basename(root_dir))
    print_tree(root_dir)