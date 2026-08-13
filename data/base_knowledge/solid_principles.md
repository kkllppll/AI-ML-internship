# SOLID Principles

## Overview

SOLID is a set of five object-oriented design principles introduced (and later collected under this acronym) based on the work of Robert C. Martin. Together they aim to make software more understandable, flexible, and maintainable by guiding how responsibilities should be divided between classes and how those classes should depend on one another.

## Principles

### SRP

Single Responsibility Principle — a class should have one, and only one, reason to change.

### OCP

Open/Closed Principle — software entities should be open for extension but closed for modification.

### LSP

Liskov Substitution Principle — objects of a derived class must be substitutable for objects of the base class without breaking correctness.

### ISP

Interface Segregation Principle — clients should not be forced to depend on interfaces they do not use.

### DIP

Dependency Inversion Principle — high-level modules should depend on abstractions, not on low-level concrete implementations.

## Section 1: SRP in Practice

A class following SRP has a single, well-defined job — for example, a `ChatSession` class that manages conversation state should not also handle writing logs to disk. When a class accumulates multiple responsibilities, a change to one responsibility (like switching log formats) risks breaking unrelated behavior (like message history), and the class becomes harder to test in isolation. The practical signal that SRP is being violated is a class whose methods can be grouped into clusters that never call each other — that's usually two classes pretending to be one.

## Section 2: SRP and the "Reason to Change"

"One reason to change" doesn't mean "one method" — a class can have several methods and still satisfy SRP as long as they all serve the same responsibility, driven by the same stakeholder or business concern. A `VectorStore` class with `add_text`, `search`, and `save` methods still satisfies SRP because all three methods serve one responsibility: managing the vector index. If that class also handled parsing CLI arguments, those would be two different reasons to change, owned by two different concerns, and should be split.

## Section 3: OCP in Practice

Open/Closed means you should be able to add new behavior without editing existing, already-tested code. A common way to achieve this is through abstraction: instead of a function with a growing `if model_type == "openai": ... elif model_type == "huggingface": ...` chain, define an interface (or `Protocol`) that each embedding provider implements, and add new providers as new classes rather than new branches in an existing function. Every time an `if/elif` chain grows to accommodate a new case, that's a signal OCP is being violated.

### More on OCP

Strict OCP is an ideal, not always fully achievable — some level of modification is often unavoidable. The pragmatic reading is: design the parts of your system most likely to change (embedding providers, storage backends, LLM providers) behind abstractions, and accept that some code, like a top-level CLI entry point, will always need direct edits when new features are added.

## Section 4: LSP in Practice

Liskov Substitution says that if `Dog` is a subclass of `Animal`, any code that works correctly with an `Animal` should also work correctly if a `Dog` is passed in instead — without needing to know or check which specific subclass it received. A classic LSP violation is a `Square` class that inherits from `Rectangle` but overrides `set_width` to also change the height (to preserve "squareness") — this breaks any code that assumes setting a rectangle's width doesn't affect its height, even though `Square` is conceptually a rectangle.

## Section 5: Detecting LSP Violations

A practical smell for LSP violations is a subclass that throws `NotImplementedError` for a method the base class defines, or that requires callers to `isinstance()`-check the concrete type before calling a method safely. If code needs to know which subclass it's dealing with in order to use it correctly, the inheritance relationship is lying — the subclass isn't truly substitutable, and composition (or a different, smaller interface) is usually a better fit than inheritance in that case.

## Section 6: ISP in Practice

Interface Segregation says it's better to have several small, specific interfaces than one large, general-purpose interface that forces implementers to support methods they don't need. A `Storage` interface with `save`, `load`, `delete`, `list_all`, and `backup` methods forces a simple in-memory store to implement `backup` even if it never needs it. Splitting into smaller interfaces (`Readable`, `Writable`, `Deletable`) lets each class implement only what it actually supports, and lets client code depend only on the subset of behavior it actually uses.

## Section 7: ISP and "Fat" Interfaces

"Fat" interfaces — ones with many unrelated methods — tend to accumulate over time as new features are bolted onto an existing class rather than modeled as new, focused interfaces. The cost isn't just implementation burden; it's that every client of a fat interface is coupled to methods it doesn't call, meaning a change to any method (even ones the client never uses) can force a client to recompile, retest, or re-review code that logically has nothing to do with the change.

## Section 8: DIP in Practice

Dependency Inversion is the principle that DI (Dependency Injection) implements mechanically. Instead of a high-level module (like `SearchSession`) directly constructing a low-level module (like an `OpenAI` client) inside itself, both should depend on an abstraction — in Python, this is often just "depend on an object passed into the constructor" rather than "import and instantiate the concrete class directly." This inversion is what makes it possible to substitute a fake client in tests without modifying `SearchSession` at all.

## Section 9: Why "Inversion"

The word "inversion" refers to a shift in the traditional direction of dependency: naturally, high-level business logic tends to depend on low-level implementation details (a `ReportGenerator` importing and calling a specific `MySQLDatabase` class directly). DIP inverts this so that the low-level detail depends on an abstraction defined by the high-level module's needs — the database class implements an interface the report generator defines, rather than the report generator adapting itself to the database's specific API.

## Section 10: SOLID as a Whole

The five SOLID principles reinforce each other rather than operating independently: applying DIP often requires first applying ISP (small, focused interfaces are easier to depend on abstractly), and a class that violates SRP is also more likely to violate OCP, since a class doing too many things has too many unrelated reasons to be modified. SOLID isn't a checklist to apply mechanically to every class — it's a set of pressure-release valves for the specific pain points (rigidity, fragility, immobility) that emerge as a codebase grows and requirements change.
