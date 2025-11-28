import json

from typing import List, Dict, Any, Optional


# ---------- Agent 1: Product Catalog Agent ----------

class ProductCatalogAgent:
    """
    Agent 1:
    - Loads products from a JSON database
    - Provides search, filter, and recommendation functions
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.products = self._load_products()

    def _load_products(self) -> List[Dict[str, Any]]:
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Support two common formats:
                # 1) A top-level list of product dicts
                # 2) A dict with a "products" key containing the list
                if isinstance(data, list):
                    return data
                if isinstance(data, dict):
                    if "products" in data and isinstance(data["products"], list):
                        return data["products"]
                    # As a fallback, return the first list value found in the dict
                    for v in data.values():
                        if isinstance(v, list):
                            return v
                # If none of the above matched, return empty list
                print(f"Unexpected products JSON structure at {self.db_path}; expected list or dict with 'products' key.")
                return []
        except FileNotFoundError:
            # If the products DB is missing, return an empty list so the app can still run.
            print(f"Products DB not found at {self.db_path}. Continuing with empty catalog.")
            return []
        except json.JSONDecodeError as e:
            print(f"Error decoding products JSON ({self.db_path}): {e}")
            return []

    def get_all(self) -> List[Dict[str, Any]]:
        return self.products

    def search_by_name_keyword(self, query: str) -> List[Dict[str, Any]]:
        q = query.lower()
        return [p for p in self.products if q in p["name"].lower()]

    def filter_by_category(self, category: str) -> List[Dict[str, Any]]:
        c = category.lower()
        return [p for p in self.products if c in p["category"].lower()]

    def filter_by_price_max(self, max_price: int) -> List[Dict[str, Any]]:
        return [p for p in self.products if p["price"] <= max_price]

    def filter_by_price_range(self, min_price: int, max_price: int) -> List[Dict[str, Any]]:
        return [
            p for p in self.products
            if min_price <= p["price"] <= max_price
        ]

    def get_top_rated(self, limit: int = 3) -> List[Dict[str, Any]]:
        return sorted(self.products, key=lambda p: p.get("rating", 0), reverse=True)[:limit]

    def keyword_score_search(self, keyword: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Basic 'AI-like' keyword search:
        - keyword in name/brand/category/description
        - sort by score + rating
        """
        keyword = keyword.lower()
        scored = []
        for p in self.products:
            text = f"{p['name']} {p['brand']} {p['category']} {p.get('description', '')}".lower()
            score = text.count(keyword)
            if score > 0:
                scored.append((score + p.get("rating", 0) / 5.0, p))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [p for _, p in scored[:limit]]


# ---------- Agent 2: FAQ Agent ----------

class FAQAgent:
    """
    Agent 2:
    - Loads FAQs from a JSON database
    - Returns the best matching FAQ answer for a question
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.faqs = self._load_faqs()

    def _load_faqs(self) -> List[Dict[str, Any]]:
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            # Missing FAQ DB is non-fatal; just return empty list
            print(f"FAQ DB not found at {self.db_path}. Continuing without FAQs.")
            return []
        except json.JSONDecodeError as e:
            print(f"Error decoding FAQ JSON ({self.db_path}): {e}")
            return []

    def find_best_match(self, user_query: str) -> Optional[Dict[str, Any]]:
        """
        Simple keyword overlap matching:
        - token overlap between user query and faq question
        """
        uq = user_query.lower()
        uq_tokens = set(uq.replace("?", "").split())
        best_score = 0
        best_faq = None

        for faq in self.faqs:
            q_tokens = set(faq["question"].lower().replace("?", "").split())
            common = uq_tokens.intersection(q_tokens)
            score = len(common)
            if score > best_score:
                best_score = score
                best_faq = faq

        # small threshold to avoid random matches
        if best_score == 0:
            return None
        return best_faq


# ---------- Agent 3: Support / Orchestrator Agent (A2A + LLM) ----------

class SupportAgent:
    """
    Main AI Agent:
    - Talks to user
    - Routes query to ProductCatalogAgent or FAQAgent (A2A style)
    - Uses Gemini LLM to generate final natural-language answer (if available)
    """

    def __init__(self,
                 product_agent: ProductCatalogAgent,
                 faq_agent: FAQAgent,
                 llm_model=None):
        self.product_agent = product_agent
        self.faq_agent = faq_agent
        self.llm_model = llm_model  # google.generativeai.GenerativeModel or None

    def handle_query(self, user_query: str) -> str:
        uq = user_query.strip()
        if not uq:
            return "Please type your question about products, prices, or support."

        uq_lower = uq.lower()
        # We will keep computing a "fallback" answer and pass it to LLM for refinement.

        # 1) Greetings / small talk
        if any(word in uq_lower for word in ["hello", "hi ", "hii", "hey", "namaste", "radhe radhe"]):
            fallback = (
                "Hello 👋, I’m RetailSense – your AI shopping assistant.\n"
                "You can ask me about products, prices, offers, delivery, returns, etc."
            )
            return self._llm_answer(uq, context="", fallback=fallback)

        # 2) If query looks like support / policy / delivery / refund → go to FAQAgent
        if any(word in uq_lower for word in ["delivery", "return", "refund", "cancel", "track", "payment", "cod", "cash on delivery", "order"]):
            faq = self.faq_agent.find_best_match(uq)
            if faq:
                context = f"FAQ:\nQ: {faq['question']}\nA: {faq['answer']}"
                fallback = f"Here is what I found related to your question:\n\nQ: {faq['question']}\nA: {faq['answer']}"
                return self._llm_answer(uq, context=context, fallback=fallback)
            # if FAQ not found, we continue to product logic

        # 3) Product-related logic

        # 3a) Show all products
        if "all products" in uq_lower or "show products" in uq_lower or "list products" in uq_lower:
            products = self.product_agent.get_all()
            fallback = self._format_product_list(
                products,
                header="Here are all the products currently in our catalog:"
            )
            return self._llm_answer(uq, context=fallback, fallback=fallback)

        # 3b) Price-based intent (under 15000, below 2000, etc.)
        max_price = self._extract_max_price(uq_lower)
        if max_price is not None:
            category = self._guess_category(uq_lower)
            products = self.product_agent.filter_by_price_max(max_price)
            if category:
                products = [p for p in products if category.lower() in p["category"].lower()]
                if products:
                    fallback = self._format_product_list(
                        products,
                        header=f"Here are some {category.lower()} under ₹{max_price}:"
                    )
                    return self._llm_answer(uq, context=fallback, fallback=fallback)
                fallback = f"Sorry, I couldn't find any {category.lower()} under ₹{max_price}."
                return self._llm_answer(uq, context="", fallback=fallback)
            else:
                if products:
                    fallback = self._format_product_list(
                        products,
                        header=f"Here are some products under ₹{max_price}:"
                    )
                    return self._llm_answer(uq, context=fallback, fallback=fallback)
                fallback = f"Sorry, I couldn't find any products under ₹{max_price}."
                return self._llm_answer(uq, context="", fallback=fallback)

        # 3c) Recommendation intent (best, recommend, suggest)
        if any(word in uq_lower for word in ["best", "recommend", "suggest", "top"]):
            category = self._guess_category(uq_lower)
            products = self.product_agent.get_all()
            if category:
                products = [p for p in products if category.lower() in p["category"].lower()]
            products = sorted(products, key=lambda p: p.get("rating", 0), reverse=True)[:3]
            if not products:
                fallback = "I couldn't find matching products to recommend right now."
                return self._llm_answer(uq, context="", fallback=fallback)
            fallback = self._format_recommendation(products, category)
            return self._llm_answer(uq, context=fallback, fallback=fallback)

        # 3d) Comparison intent: "compare X and Y"
        if "compare" in uq_lower and " and " in uq_lower:
            fallback = self._handle_compare(uq)
            return self._llm_answer(uq, context=fallback, fallback=fallback)

        # 3e) Generic keyword search by name / brand / category
        keyword = self._extract_keyword(uq_lower)
        if keyword:
            products = self.product_agent.keyword_score_search(keyword)
            if products:
                fallback = self._format_product_list(
                    products,
                    header=f"Here are some results related to '{keyword}':"
                )
                return self._llm_answer(uq, context=fallback, fallback=fallback)

        # 4) Fallback help text
        fallback = (
            "I’m not fully sure what you need.\n\n"
            "You can ask me things like:\n"
            "- \"mobiles under 15000\"\n"
            "- \"recommend best headphones\"\n"
            "- \"compare Realme and Samsung mobile\"\n"
            "- \"what is your return policy\"\n"
            "- \"is cash on delivery available\""
        )
        return self._llm_answer(uq, context="", fallback=fallback)

    # ---------- LLM integration (Gemini) ----------

    def _llm_answer(self, user_query: str, context: str, fallback: str) -> str:
        """
        Use Gemini to rewrite / enrich the answer using the structured CONTEXT.
        If LLM not configured or fails, return the fallback answer.
        """
        if self.llm_model is None:
            return fallback

        prompt = (
            "You are RetailSense, an AI assistant for an e-commerce website.\n"
            "You must ONLY use the structured data and FAQs given below. "
            "If something is not in the data, be honest and say you are not sure.\n\n"
            f"USER QUESTION:\n{user_query}\n\n"
            f"STRUCTURED DATA (Products / FAQs / Comparisons):\n{context}\n\n"
            "Now give a clear, friendly answer for the customer. "
            "Keep it short and easy to understand, and do not invent products.\n"
        )

        try:
            response = self.llm_model.generate_content(prompt)
            text = getattr(response, "text", None)
            if not text:
                return fallback
            return text
        except Exception as e:
            # In case of quota error, network error etc.
            print(f"LLM error: {e}")
            return fallback

    # ---------- Helper methods ----------

    def _extract_max_price(self, text: str) -> Optional[int]:
        """
        Extract max price from text.
        Supports patterns like:
        - under 15000
        - below 10k
        - under ₹2,000
        """
        cleaned = (
            text.replace("rs.", "")
            .replace("rs", "")
            .replace("₹", "")
            .replace(",", "")
            .replace("k", "000")  # 10k -> 10000
        )
        words = cleaned.split()
        numbers = []
        for w in words:
            if w.isdigit():
                numbers.append(int(w))
        if not numbers:
            return None
        return numbers[0]

    def _guess_category(self, text: str) -> Optional[str]:
        if any(w in text for w in ["mobile", "phone", "smartphone"]):
            return "Mobiles"
        if any(w in text for w in ["shoe", "sneaker"]):
            return "Shoes"
        if any(w in text for w in ["headphone", "earbud", "earphone", "earbuds"]):
            return "Headphones"
        if any(w in text for w in ["t-shirt", "shirt", "cloth"]):
            return "Clothing"
        if any(w in text for w in ["laptop"]):
            return "Electronics"
        return None

    def _extract_keyword(self, text: str) -> Optional[str]:
        tokens = [t for t in text.split() if len(t) > 2]
        if not tokens:
            return None
        return tokens[-1]

    def _handle_compare(self, query: str) -> str:
        part = query.lower().split("compare", 1)[-1]
        if " and " not in part:
            return "Please say something like: compare Realme mobile and Samsung mobile."
        left, right = part.split(" and ", 1)
        left = left.strip()
        right = right.strip()

        left_products = self.product_agent.keyword_score_search(left, limit=1)
        right_products = self.product_agent.keyword_score_search(right, limit=1)

        if not left_products or not right_products:
            return "I couldn't find enough products to compare. Try specifying brand or product type more clearly."

        a = left_products[0]
        b = right_products[0]

        lines = [
            f"Here is a quick comparison between **{a['name']}** and **{b['name']}**:",
            "",
            f"- Price: ₹{a['price']} vs ₹{b['price']}",
            f"- Rating: ⭐ {a['rating']} vs ⭐ {b['rating']}",
            f"- Category: {a['category']} vs {b['category']}",
            "",
        ]

        if a["price"] < b["price"]:
            price_comment = f"{a['name']} is cheaper."
        elif a["price"] > b["price"]:
            price_comment = f"{b['name']} is cheaper."
        else:
            price_comment = "Both have similar pricing."

        if a["rating"] > b["rating"]:
            rating_comment = f"{a['name']} has slightly better customer rating."
        elif a["rating"] < b["rating"]:
            rating_comment = f"{b['name']} has slightly better customer rating."
        else:
            rating_comment = "Both are rated similarly by customers."

        lines.append(price_comment)
        lines.append(rating_comment)

        return "\n".join(lines)

    def _format_product_list(self, products: List[Dict[str, Any]], header: str = "") -> str:
        if not products:
            return "No matching products found."
        lines = []
        if header:
            lines.append(header)
            lines.append("")
        for p in products:
            line = (
                f"- {p['name']} (₹{p['price']}) | {p['category']} | "
                f"Brand: {p['brand']} | ⭐ {p['rating']} | Stock: {p['stock']}"
            )
            lines.append(line)
        return "\n".join(lines)

    def _format_recommendation(self, products: List[Dict[str, Any]], category: Optional[str]) -> str:
        header = "Here are some of the best options"
        if category:
            header += f" in {category.lower()}"
        header += " based on ratings and price:"
        lines = [header, ""]
        for p in products:
            lines.append(
                f"- {p['name']} (₹{p['price']}) | ⭐ {p['rating']} | {p.get('description', '')}"
            )
        lines.append("")
        lines.append("You can ask me to compare any two of these products as well.")
        return "\n".join(lines)
