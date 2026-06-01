from graph.global_graph import GlobalGraph

def main():
    app = GlobalGraph()

    while True:
        q = input("User: ")
        if q in ["exit", "quit"]:
            break

        print(app.run(q))

if __name__ == "__main__":
    main()