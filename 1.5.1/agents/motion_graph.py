import os
import re
from typing import TypedDict, Annotated, Literal, Optional

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from llm.llm_client import HelloAgentsLLM
from tools.tools import ToolExecutor


# =========================
# STATE
# =========================
class MotionState(TypedDict):
    messages: Annotated[list, add_messages]
    user_input: str

    action: str
    tool_result: str
    final_answer: str

    step: str
    loop_count: int


# =========================
# GRAPH
# =========================
class MotionGraph:

    def __init__(self, llm: HelloAgentsLLM, tool_executor: ToolExecutor, max_steps: int = 3):
        self.llm = llm
        self.tool_executor = tool_executor
        self.max_steps = max_steps
        self.graph = self.build()

    # =========================
    # THINK NODE
    # =========================
    def think_node(self, state: MotionState):

        prompt = f"""
你是运动动作分析Agent。

用户问题：
{state["user_input"]}

已有工具结果：
{state.get("tool_result", "")}

规则：
1. 如果没有工具结果 → 必须调用 MotionCompare
2. 如果已有工具结果 → 必须总结并 Finish
3. 只输出 Action

格式：
Thought: ...
Action: MotionCompare[100,101] 或 Finish[...]
"""

        response = self.llm.think([
            {"role": "user", "content": prompt}
        ])

        return {"action": response, "step": "thinking"}

    # =========================
    # PARSE NODE
    # =========================
    def parse_node(self, state: MotionState):

        text = state["action"]

        if not text:
            return {"step": "error"}

        text = text.strip()

        # ❗❗关键修复1：必须优先判断 Finish
        if text.startswith("Finish"):
            return {
                "final_answer": text,
                "step": "finish"
            }

        # extract tool
        match = re.search(r"(\w+)\[(.*?)\]", text)

        if not match:
            return {"step": "error"}

        tool_name = match.group(1)
        tool_input = match.group(2)

        nums = re.findall(r"\d+", tool_input)

        if len(nums) >= 2:
            tool_input = f"{nums[0]},{nums[1]}"

        return {
            "action": f"{tool_name}[{tool_input}]",
            "step": "parsed"
        }

    # =========================
    # TOOL NODE
    # =========================
    def tool_node(self, state: MotionState):

        action = state["action"]

        if not action:
            return {"tool_result": "empty action", "step": "error"}

        match = re.search(r"(\w+)\[(.*?)\]", action)

        if not match:
            return {"tool_result": "parse failed", "step": "error"}

        tool_name = match.group(1)
        tool_input = match.group(2)

        # ❗❗关键修复2：防止 Finish 进入 tool
        if tool_name.lower() == "finish":
            return {
                "final_answer": tool_input,
                "step": "finish"
            }

        try:
            tool_func = self.tool_executor.getTool(tool_name)
        except Exception as e:
            return {
                "tool_result": f"Tool not found: {tool_name}",
                "step": "error"
            }

        args = [x.strip() for x in tool_input.split(",")]

        def fix(x):
            if not x.endswith(".npz"):
                x += ".npz"
            return os.path.join("data", "npz", x)

        if len(args) >= 2:
            a, b = fix(args[0]), fix(args[1])
            result = tool_func(a, b)
        else:
            result = "参数错误"

        return {
            "tool_result": result,
            "step": "observed"
        }

    # =========================
    # CHECK NODE（核心终止逻辑）
    # =========================
    def check_node(self, state: MotionState):

        loop = state.get("loop_count", 0) + 1

        # ✔ 已完成
        if state.get("step") == "finish":
            return {"next": "end", "final_answer": state.get("final_answer")}

        # ✔ tool结果 → 进入下一轮总结
        if state.get("tool_result"):
            return {
                "next": "think",
                "loop_count": loop
            }

        # ✔ 防止死循环
        if loop >= self.max_steps:
            return {
                "next": "end",
                "final_answer": "达到最大迭代次数"
            }

        return {
            "next": "think",
            "loop_count": loop
        }

    # =========================
    # BUILD GRAPH
    # =========================
    def build(self):

        g = StateGraph(MotionState)

        g.add_node("think", self.think_node)
        g.add_node("parse", self.parse_node)
        g.add_node("tool", self.tool_node)
        g.add_node("check", self.check_node)

        g.add_edge(START, "think")
        g.add_edge("think", "parse")
        g.add_edge("parse", "tool")
        g.add_edge("tool", "check")

        g.add_conditional_edges(
            "check",
            lambda x: x["next"],
            {
                "think": "think",
                "end": END
            }
        )

        return g.compile()

    # =========================
    # RUN
    # =========================
    def run(self, question: str):

        state = {
            "messages": [],
            "user_input": question,
            "action": "",
            "tool_result": "",
            "final_answer": "",
            "step": "",
            "loop_count": 0
        }

        result = None

        for out in self.graph.stream(state):
            for _, v in out.items():
                if isinstance(v, dict):
                    if "final_answer" in v:
                        result = v["final_answer"]
                    elif "tool_result" in v:
                        state["tool_result"] = v["tool_result"]
                    elif "loop_count" in v:
                        state["loop_count"] = v["loop_count"]

        return result or state.get("tool_result", "无结果")