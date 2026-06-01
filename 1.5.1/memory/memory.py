from collections import deque

class WorkingMemory:
    """
    最简单会话记忆系统（滑动窗口）
    """

    def __init__(self, max_size: int = 10):
        # 使用 deque 自动维护队列
        self.memory = deque(maxlen=max_size)

    # ================== 添加记忆 ==================
    def add(self, role: str, content: str):
        self.memory.append({
            "role": role,
            "content": content
        })

    # ================== 获取全部记忆 ==================
    def get(self):
        return list(self.memory)

    # ================== 清空记忆 ==================
    def clear(self):
        self.memory.clear()

    # ================== 删除最旧一条 ==================
    def pop_oldest(self):
        if self.memory:
            self.memory.popleft()

    # ================== 长度 ==================
    def size(self):
        return len(self.memory)