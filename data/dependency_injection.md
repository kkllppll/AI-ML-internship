# Dependency Injection

## Overview

Dependency Injection (DI) is a software design technique in which an object's dependencies are provided from the outside rather than created internally. It promotes loose coupling, improves testability, and makes applications easier to maintain. Constructor injection is the most common approach because it guarantees that required dependencies are available when an object is created.

## Benefits

- Loose coupling
- Easier unit testing
- Better maintainability
- Improved flexibility

## Python Example

```python
class Service:
    pass

class Controller:
    def __init__(self, service: Service):
        self.service = service
```

## Best Practices

Prefer constructor injection, depend on abstractions where practical, and avoid service locators.

## Section 1: Constructor Injection

Constructor injection passes dependencies as arguments to a class's `__init__` method. This is the most explicit form of DI because the dependency is required at object creation time — the object simply cannot exist in an invalid state. It also makes dependencies visible in the class signature, which serves as documentation. Most Python dependency injection frameworks, such as `dependency-injector` or `punq`, are built around this pattern because it plays well with immutability and makes unit testing straightforward: a test can simply pass in a mock or stub object instead of a real one.

## Section 2: Setter Injection

Setter injection provides dependencies through public setter methods or properties after the object has already been constructed. This is useful when a dependency is optional or when it may need to change during the object's lifetime, such as swapping a logging backend at runtime. The tradeoff is that an object can temporarily exist in a partially configured state — nothing prevents code from calling a method before the setter has been invoked, which can lead to `AttributeError` or `NoneType` bugs that are harder to catch than the equivalent constructor-injection failure.

## Section 3: Interface Injection

Interface injection requires a dependent class to implement an interface that exposes a method for injecting the dependency. This pattern is more common in statically typed languages like Java or C#, where interfaces are first-class constructs enforced by the compiler. In Python, this is usually approximated with abstract base classes (`abc.ABC`) or `typing.Protocol`, since Python does not enforce interface implementation at compile time. Interface injection is rarely necessary in Python codebases; constructor injection combined with type hints is usually sufficient and less ceremonious.

## Section 4: Dependency Injection Containers

A DI container (or IoC container) is a framework component responsible for constructing objects and automatically resolving their dependencies based on configuration or type annotations. Instead of manually wiring every object graph by hand, a container inspects constructor signatures and injects the correct implementation. Frameworks like FastAPI's `Depends()` system, Spring in Java, or `dependency-injector` in Python all implement variations of this idea. Containers are valuable in large applications with deep dependency graphs, but for small scripts or CLIs, manual wiring is often clearer and avoids the "magic" that containers can introduce.

## Section 5: DI and the Dependency Inversion Principle

Dependency Injection is the mechanism; the Dependency Inversion Principle (the "D" in SOLID) is the design goal it serves. DIP states that high-level modules should not depend on low-level modules — both should depend on abstractions. DI is how that principle gets implemented in practice: instead of a `ChatSession` class directly instantiating an `OpenAI` client inside its constructor, the client is created elsewhere and passed in, so `ChatSession` only depends on an abstraction (or at least an externally-owned instance) rather than a concrete, hardcoded implementation.

## Section 6: Testing Benefits

The single biggest practical reason teams adopt DI is testability. When a class receives its dependencies from outside, a test can substitute a real dependency with a mock, stub, or fake without touching the class's internals. For example, a class that depends on an `EmailSender` interface can be tested by injecting a `FakeEmailSender` that records calls instead of actually sending emails. Without DI, testing such a class would require monkeypatching internals or hitting real external services, both of which make tests slower, flakier, and harder to reason about.

## Section 7: Common Anti-Patterns

A frequent anti-pattern is the Service Locator, where a class asks a global registry for its dependencies (`ServiceLocator.get("logger")`) instead of receiving them directly. This hides the class's real dependencies, since they no longer appear in its constructor signature, making the code harder to test and reason about. Another anti-pattern is "constructor overload" — injecting so many dependencies into a single constructor that it becomes a signal the class is violating the Single Responsibility Principle and should be split into smaller, more focused classes.

## Section 8: DI in Python Specifically

Python's dynamic typing means DI is often lighter-weight than in statically typed languages — there is no strict need for interfaces, and duck typing already provides a form of implicit abstraction. Many Python projects use plain constructor injection with type hints (`def __init__(self, client: OpenAI)`) without any container at all. Full DI frameworks become more valuable as the number of dependencies and environments (dev, test, prod) grows, since they let you swap wiring configuration without touching business logic.

## Section 9: DI vs Global State

The opposite of DI is relying on global variables, singletons, or module-level state that classes reach out and read directly. Global state creates hidden coupling: two unrelated pieces of code can silently affect each other through a shared mutable global, and tests running in sequence can leak state between each other. DI avoids this by making every dependency an explicit, traceable argument, which is one reason it's considered a core practice for writing maintainable, thread-safe, and testable software.

## Section 10: When Not to Use DI

DI adds indirection, and indirection has a cost. For a small script with one or two dependencies that will never be swapped or mocked, wiring everything through constructors and containers can be over-engineering. DI earns its complexity when a class has multiple genuinely swappable dependencies (different environments, testing needs, or multiple implementations of the same interface). As with most design patterns, the goal is managing complexity, not maximizing abstraction for its own sake — YAGNI applies here as much as anywhere else.
