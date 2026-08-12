import time

class StopController:
    """Контролер критеріїв зупинки ReAct-агента.
    
    Об'єднує max_steps, token budget, timeout та loop detection
    в єдиний інтерфейс. Виклик should_stop() на кожній ітерації
    повертає (bool, str) — чи зупинятися та причину.
    """
    
    def __init__(
        self,
        max_steps: int = 10,
        max_tokens: int = 50_000,
        timeout: float = 120.0,
        max_repeats: int = 3
    ):
        self.max_steps = max_steps
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_repeats = max_repeats
        self.start_time = time.time()
        self.total_tokens = 0
        self.tool_call_history: list[str] = []
    
    def should_stop(
        self,
        step: int,
        tokens_used: int,
        last_tool_call: str | None
    ) -> tuple[bool, str]:
        """Перевірити всі критерії зупинки.
        
        Returns:
            (True, причина) якщо треба зупинитися,
            (False, "") якщо можна продовжувати.
        """
        self.total_tokens += tokens_used
        
        # 1. Max steps
        if step >= self.max_steps:
            return True, f"Досягнуто ліміт кроків ({self.max_steps})"
        
        # 2. Token budget
        if self.total_tokens >= self.max_tokens:
            return True, f"Вичерпано бюджет токенів ({self.max_tokens})"
        
        # 3. Timeout
        elapsed = time.time() - self.start_time
        if elapsed > self.timeout:
            return True, f"Таймаут ({self.timeout}s)"
        
        # 4. Loop detection
        if last_tool_call:
            self.tool_call_history.append(last_tool_call)
            recent = self.tool_call_history[-self.max_repeats:]
            if (len(recent) == self.max_repeats):
                return True, f"Зациклювання: {last_tool_call}"
        
        return False, ""