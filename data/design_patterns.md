# Design Patterns

## Section 1: What Design Patterns Are

A design pattern is a reusable, named solution to a commonly occurring problem in software design. Patterns are not finished code you copy-paste — they are templates for how to structure the relationship between classes and objects to solve a recurring problem. The Gang of Four book (Gamma, Helm, Johnson, Vlissides, 1994) catalogued 23 classic patterns and split them into three families: creational, structural, and behavioral. Knowing pattern names gives engineers a shared vocabulary — saying "use a Factory here" communicates an entire design in two words.

## Section 2: Creational Patterns

Creational patterns deal with object creation, abstracting away the instantiation process so a system is not tightly coupled to how its objects are created. The main creational patterns are Singleton, Factory Method, Abstract Factory, Builder, and Prototype. These patterns are useful whenever a decision about which concrete class to instantiate needs to be made dynamically — for example, choosing which embedding provider (OpenAI vs a local model) to construct based on a config flag, without the calling code needing to know the difference.

## Section 3: Singleton Pattern

Singleton ensures a class has only one instance and provides a global point of access to it. It's commonly used for things like configuration objects, logging, or connection pools where having multiple instances would be wasteful or cause inconsistent state. Singleton is also one of the most criticized patterns in modern software design, because it introduces global state, makes unit testing harder (tests can leak state through the shared instance), and often hides a dependency that should have been passed explicitly via dependency injection instead.

## Section 4: Factory Method Pattern

The Factory Method pattern defines an interface for creating an object but lets subclasses decide which class to instantiate. Instead of calling a constructor directly (`OpenAIEmbeddings()`), calling code asks a factory function or method for an embedding provider, and the factory decides whether to return an OpenAI-backed or HuggingFace-backed implementation. This decouples client code from concrete classes, and is especially useful when a system needs to support multiple interchangeable backends selected at runtime — exactly the kind of flexibility a RAG pipeline benefits from when swapping embedding models.

## Section 5: Builder Pattern

The Builder pattern separates the construction of a complex object from its representation, allowing the same construction process to create different representations. It's typically used when an object has many optional parameters or must be built in multiple steps — think of chaining `.set_model(...).set_temperature(...).build()` calls to construct a chat request. Builders avoid the "telescoping constructor" problem, where a constructor accumulates so many optional parameters that calls become unreadable (`Foo(a, None, None, True, None, 5)`).

## Section 6: Structural Patterns

Structural patterns deal with how classes and objects are composed to form larger structures while keeping those structures flexible and efficient. The main structural patterns are Adapter, Decorator, Facade, Proxy, and Composite. These patterns focus on relationships between entities — how one object can stand in for another, wrap another to add behavior, or simplify a subsystem's interface for external callers, without exposing the internal complexity of the parts being composed.

## Section 7: Adapter and Facade Patterns

The Adapter pattern converts the interface of one class into an interface that a client expects, allowing otherwise incompatible classes to work together — for example, wrapping a third-party API client so it matches the interface your application already depends on. The Facade pattern provides a simplified, unified interface to a complex subsystem of classes. A `SearchSession` class that internally coordinates embeddings, a vector store, and an LLM call is effectively a facade: callers interact with one simple `query()` method instead of manually orchestrating three separate subsystems.

## Section 8: Behavioral Patterns

Behavioral patterns are concerned with algorithms and the assignment of responsibilities between objects — how objects communicate and cooperate. The main behavioral patterns are Strategy, Observer, Command, Iterator, and Template Method. These patterns become important once a system has to support multiple interchangeable behaviors (Strategy), needs to notify multiple listeners of an event (Observer), or wants to represent a request or action as an object that can be queued, logged, or undone (Command).

## Section 9: Strategy Pattern

The Strategy pattern defines a family of interchangeable algorithms, encapsulates each one, and lets the algorithm vary independently from the client that uses it. A common example is choosing between different chunking strategies for a RAG pipeline — sentence-based chunking, fixed-token chunking, or semantic chunking — where each strategy implements the same `chunk(text) -> list[str]` interface, and the calling code doesn't need to know which specific strategy is active. This pattern favors composition over inheritance, avoiding large if/else or switch statements scattered throughout a codebase.

## Section 10: Choosing When to Apply a Pattern

Design patterns solve real problems, but applying one where it isn't needed adds unnecessary indirection and cognitive overhead — a phenomenon sometimes called "pattern fever." The right time to introduce a pattern is when a concrete, recurring problem appears (duplicated object-construction logic, an explosion of conditional branches, tight coupling to a concrete class that needs to vary) rather than applying patterns preemptively because they exist. As with most architectural decisions, patterns should be justified by the problem they solve, not used as a checklist to prove design sophistication.
