from mcp.mcp_client import SimpleMCPClient


class CookClient:
    def __init__(self):
        self.client = SimpleMCPClient("npx -y howtocook-mcp")

    def run(self, query: str):

        # ===== 今天吃什么 =====
        if "吃什么" in query:
            data = self.client.call_tool(
                "mcp_howtocook_whatToEat",
                {"peopleCount": 2}
            )
            return self.format_menu(data)

        # ===== 菜谱查询 =====
        elif "菜谱" in query or "做" in query:
            data = self.client.call_tool(
                "mcp_howtocook_getRecipeById",
                {"query": query}
            )
            return self.format_recipe(data)

        # ===== 一周菜单 =====
        elif "一周" in query:
            data = self.client.call_tool(
                "mcp_howtocook_recommendMeals",
                {
                    "peopleCount": 2,
                    "allergies": [],
                    "avoidItems": []
                }
            )
            return self.format_menu(data)

        # ===== 默认推荐 =====
        else:
            data = self.client.call_tool(
                "mcp_howtocook_whatToEat",
                {"peopleCount": 2}
            )
            return self.format_menu(data)

    # ================= 美化输出 =================

    def format_menu(self, data):
        if not data:
            return "❌ 没有获取到菜单"

        dishes = data.get("dishes", [])

        text = "🍽 推荐菜单（2人份）\n\n"

        for d in dishes:
            name = d.get("name", "").replace("的做法", "")
            desc = d.get("description", "")
            ingredients = d.get("ingredients", [])[:5]

            text += f"🥘 {name}\n"

            # 提取难度
            if "难度" in desc:
                difficulty = desc.split("难度：")[-1].strip()
                text += f"难度：{difficulty}\n"

            ing_text = "、".join([i["name"] for i in ingredients if "name" in i])
            text += f"👉 {ing_text}\n\n"

        text += "👉 搭配均衡，适合日常饮食 👍"

        return text

    def format_recipe(self, data):
        if not data:
            return "❌ 没找到菜谱"

        # 有些返回是列表
        if isinstance(data, list):
            data = data[0]

        name = data.get("name", "").replace("的做法", "")
        desc = data.get("description", "")
        ingredients = data.get("ingredients", [])

        text = f"🍳 {name}\n\n"

        if desc:
            text += desc.split("\n\n")[0] + "\n\n"

        text += "🧂 食材：\n"
        for ing in ingredients[:8]:
            text += f"- {ing.get('name','')}\n"

        return text