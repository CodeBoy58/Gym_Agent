from dotenv import load_dotenv
import os
from typing import TypedDict, Annotated

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# ================== modules ==================
from llm.llm_client import HelloAgentsLLM
from graph.graph import create_search_assistant
from agents.motion_graph import MotionGraph
from mcp.cook_client import CookClient
from rag.milvus_retriever import MilvusRAGRetriever
from memory.memory import WorkingMemory
from tools.tools import ToolExecutor, motion_compare


# ================== load env ==================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, "config", ".env"))


# ========================================= STATE =========================================
class GlobalState(TypedDict):
    messages: Annotated[list, add_messages]
    user_input: str
    route: str
    result: str


# ========================================= GLOBAL GRAPH =========================================
class GlobalGraph:

    def __init__(self):

        # ===== base =====
        self.llm = HelloAgentsLLM()
        self.memory = WorkingMemory(max_size=10)

        # ===== tool system (⭐关键修复) =====
        self.tool_executor = ToolExecutor()
        self.tool_executor.registerTool(
            "MotionCompare",
            "compare motion npz files",
            motion_compare
        )

        # ===== subgraphs =====
        self.search_graph = create_search_assistant()

        # ⭐ FIX: 注入 tool_executor
        self.motion_graph = MotionGraph(
            llm=self.llm,
            tool_executor=self.tool_executor
        )

        self.cook_client = CookClient()
        self.rag = MilvusRAGRetriever(data_path="./data/ragdb")

        # ===== build graph =====
        self.app = self.build_graph()

    # =========================================================
    # 1️⃣ ROUTER NODE
    # =========================================================
    def router_node(self, state: GlobalState):

        text = state["user_input"].lower()

        if "搜索" in text or "联网" in text or "search" in text:
            route = "search"

        elif ("分析" in text or "对比" in text) and any(
            x in text for x in ["100", "101", ",", "和"]
        ):
            route = "motion"

        elif any(x in text for x in ["吃", "菜", "做饭", "菜单", "推荐菜"]):
            route = "cook"

        else:
            route = "chat"

        return {"route": route}

    # =========================================================
    # 2️⃣ SEARCH NODE
    # =========================================================
    def search_node(self, state: GlobalState):

        initial_state = {
            "messages": self.memory.get(),
            "user_query": "",
            "search_query": "",
            "search_results": "",
            "final_answer": "",
            "step": "start"
        }

        result = None

        for output in self.search_graph.stream(initial_state):
            for node_name, node_output in output.items():
                if node_name == "answer":
                    result = node_output.get("final_answer")

        return {"result": result or "未获取到结果"}

    # =========================================================
    # 3️⃣ MOTION NODE
    # =========================================================
    def motion_node(self, state: GlobalState):

        question = state["user_input"]

        # ⭐ FIX: tool_executor 已经注入，不再报 NoneType
        result = self.motion_graph.run(question)

        return {"result": result}

    # =========================================================
    # 4️⃣ COOK NODE
    # =========================================================
    def cook_node(self, state: GlobalState):

        text = state["user_input"]

        try:
            result = self.cook_client.run(text)
        except Exception as e:
            result = f"MCP错误: {e}"

        return {"result": result}

    # =========================================================
    # 5️⃣ CHAT NODE
    # =========================================================
    def chat_node(self, state: GlobalState):

        text = state["user_input"]

        docs = []
        try:
            docs = self.rag.search(text, top_k=3)
        except:
            pass

        context = ""
        if docs:
            context = "\n\n".join([d["text"] for d in docs])

        messages = []

        history = self.memory.get()
        if history:
            messages.extend(history[-6:])

        if context:
            messages.append({
                "role": "system",
                "content": f"资料：\n{context}"
            })

        messages.append({"role": "user", "content": text})

        result = self.llm.think(messages)

        return {"result": result}

    # =========================================================
    # 6️⃣ ROUTE SELECTOR
    # =========================================================
    def route_selector(self, state: GlobalState):
        return state["route"]

    # =========================================================
    # 7️⃣ BUILD GRAPH
    # =========================================================
    def build_graph(self):

        workflow = StateGraph(GlobalState)

        workflow.add_node("router", self.router_node)
        workflow.add_node("search", self.search_node)
        workflow.add_node("motion", self.motion_node)
        workflow.add_node("cook", self.cook_node)
        workflow.add_node("chat", self.chat_node)

        workflow.add_edge(START, "router")

        workflow.add_conditional_edges(
            "router",
            self.route_selector,
            {
                "search": "search",
                "motion": "motion",
                "cook": "cook",
                "chat": "chat"
            }
        )

        workflow.add_edge("search", END)
        workflow.add_edge("motion", END)
        workflow.add_edge("cook", END)
        workflow.add_edge("chat", END)

        return workflow.compile()

    # =========================================================
    # 8️⃣ RUN ENTRY
    # =========================================================
    def run(self, user_input: str):

        self.memory.add("user", user_input)

        state = {
            "messages": self.memory.get(),
            "user_input": user_input,
            "route": "",
            "result": ""
        }

        result = None

        for output in self.app.stream(state):
            for _, node_output in output.items():
                if "result" in node_output:
                    result = node_output["result"]

        if result:
            self.memory.add("assistant", result)

        return result