class JarvisAgent:
    def __init__(self, name):
        self.name = name

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message):
        return f"{self.name}: I received your message: {message}"
