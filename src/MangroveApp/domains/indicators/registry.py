class RuleRegistry:
    _registry = {}

    @classmethod
    def register(cls, name):
        def wrapper(fn):
            cls._registry[name] = fn
            return fn

        return wrapper

    @classmethod
    def evaluate(cls, rule, df):
        rule_type = rule["type"]
        if rule_type not in cls._registry:
            raise ValueError(f"Unknown rule type: {rule_type}")
        return cls._registry[rule_type](df, **rule.get("params", {}))
