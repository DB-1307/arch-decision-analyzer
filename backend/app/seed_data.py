"""Built-in knowledge base: criteria, architectures, ratings and weight presets.

Ratings are 1-5 on the *raw* scale of each criterion. For "lower is better"
criteria (Complexity) a 5 means "very complex"; the scoring engine inverts it.
They are deliberately coarse, opinionated defaults. Every analysis can
override any of them.
"""

CRITERIA = [
    {
        "key": "performance",
        "name": "Performance",
        "description": "Latency and throughput for typical requests, including communication overhead.",
        "higher_is_better": True,
        "default_weight": 5,
    },
    {
        "key": "scalability",
        "name": "Scalability",
        "description": "How easily the system scales with load, including scaling parts independently.",
        "higher_is_better": True,
        "default_weight": 5,
    },
    {
        "key": "maintainability",
        "name": "Maintainability",
        "description": "How easy the codebase is to understand, change and test over its lifetime.",
        "higher_is_better": True,
        "default_weight": 5,
    },
    {
        "key": "complexity",
        "name": "Complexity",
        "description": "Operational and conceptual complexity: infrastructure, deployment, debugging. Lower is better.",
        "higher_is_better": False,
        "default_weight": 5,
    },
    {
        "key": "fault_tolerance",
        "name": "Fault Tolerance",
        "description": "Ability to keep working when one part fails (failure isolation).",
        "higher_is_better": True,
        "default_weight": 0,
    },
    {
        "key": "time_to_market",
        "name": "Time to Market",
        "description": "How quickly a team can deliver the first working version.",
        "higher_is_better": True,
        "default_weight": 0,
    },
]

# (score, rationale) per criterion key.
ARCHITECTURES = [
    {
        "key": "monolithic",
        "name": "Monolithic",
        "summary": "A single deployable application containing all features, usually sharing one database.",
        "pros": [
            "Simple to develop, test and deploy as one unit",
            "Fast in-process calls between modules",
            "Easy local setup and end-to-end debugging",
            "Strong data consistency with one database",
        ],
        "cons": [
            "Must scale the whole application, even for one hot feature",
            "Codebase can become tightly coupled as it grows",
            "A single bug or memory leak can take down everything",
            "Long build and deploy cycles in large codebases",
        ],
        "best_for": ["Small teams", "MVPs and prototypes", "Well-understood, modest-scale domains"],
        "ratings": {
            "performance": (4, "In-process function calls; no network hops between features."),
            "scalability": (2, "Scales only as a whole (replicate the entire app); limited flexibility."),
            "maintainability": (3, "Simple at first, but coupling tends to grow with the codebase."),
            "complexity": (1, "One codebase, one deployment, one database."),
            "fault_tolerance": (2, "A failure in one feature can crash the whole process."),
            "time_to_market": (5, "Least upfront infrastructure; fastest path to a first release."),
        },
    },
    {
        "key": "microservices",
        "name": "Microservices",
        "summary": "Independently deployable services, each owning one business capability and its own data.",
        "pros": [
            "Scale each service independently",
            "Teams can deploy and choose technology independently",
            "Failures can be isolated to one service",
            "Clear ownership boundaries for large organisations",
        ],
        "cons": [
            "Network calls add latency and new failure modes",
            "Distributed data makes consistency and transactions hard",
            "Needs mature DevOps: CI/CD, service discovery, observability",
            "Harder to test and debug end to end",
        ],
        "best_for": ["Large or multiple teams", "High or uneven load across features", "Long-lived, evolving systems"],
        "ratings": {
            "performance": (3, "Depends on communication overhead: every cross-service call is a network hop."),
            "scalability": (5, "Each service scales independently based on its own load."),
            "maintainability": (3, "Small services are easy to change, but the system as a whole is harder to reason about."),
            "complexity": (5, "Distributed system: deployment, networking, monitoring and data consistency."),
            "fault_tolerance": (4, "Failures can be isolated with timeouts, retries and circuit breakers."),
            "time_to_market": (2, "Significant platform and infrastructure work before the first feature ships."),
        },
    },
    {
        "key": "layered",
        "name": "Layered (N-tier)",
        "summary": "Code organised into horizontal layers (presentation, business logic, data access), each depending only on the one below.",
        "pros": [
            "Clear separation of concerns; widely understood",
            "Layers can be tested and replaced independently",
            "Good fit for typical CRUD business applications",
        ],
        "cons": [
            "Requests pass through every layer, adding overhead",
            "Changes often cut across all layers",
            "Usually deployed as one unit, so scales like a monolith",
            "Risk of 'sinkhole' layers that only pass data through",
        ],
        "best_for": ["Business and CRUD applications", "Teams new to architecture patterns", "Enterprise line-of-business apps"],
        "ratings": {
            "performance": (3, "Every request traverses all layers, which adds some overhead."),
            "scalability": (2, "Usually deployed as a single unit; tiers can be scaled but not features."),
            "maintainability": (4, "Separation of concerns makes each layer easier to understand and test."),
            "complexity": (2, "Simple, well-known structure with little infrastructure overhead."),
            "fault_tolerance": (2, "A shared deployment means failures are not isolated."),
            "time_to_market": (4, "Familiar pattern with lots of framework support."),
        },
    },
    {
        "key": "modular_monolith",
        "name": "Modular Monolith",
        "summary": "One deployable application split into well-bounded modules with explicit interfaces, without network boundaries.",
        "pros": [
            "Monolith simplicity with enforced module boundaries",
            "Fast in-process calls",
            "Modules can later be extracted into services",
            "Single deployment and database keep operations simple",
        ],
        "cons": [
            "Still scales as one unit",
            "Boundaries need discipline or tooling to enforce",
            "One deployment pipeline for all teams",
        ],
        "best_for": ["Growing products that may need services later", "Small to medium teams", "Domains with clear sub-areas"],
        "ratings": {
            "performance": (4, "In-process calls between modules, like a monolith."),
            "scalability": (3, "Scales as a unit, but modules can be extracted when one needs independent scaling."),
            "maintainability": (4, "Explicit module boundaries keep coupling under control."),
            "complexity": (2, "Single deployment; boundaries add modest design effort."),
            "fault_tolerance": (2, "Shared process: a crash affects all modules."),
            "time_to_market": (4, "Nearly as quick to start as a monolith."),
        },
    },
    {
        "key": "event_driven",
        "name": "Event-Driven",
        "summary": "Components communicate asynchronously by producing and consuming events through a broker.",
        "pros": [
            "Loose coupling: producers don't know consumers",
            "Handles bursts by buffering events",
            "Easy to add new consumers without changing producers",
            "Natural fit for real-time and reactive workflows",
        ],
        "cons": [
            "Eventual consistency complicates reasoning",
            "Hard to trace and debug flows across events",
            "Requires a message broker and careful event schema design",
            "Ordering, duplicates and retries must be handled",
        ],
        "best_for": ["Real-time or streaming data", "Bursty workloads", "Integrating many independent systems"],
        "ratings": {
            "performance": (4, "High throughput through async processing, though end-to-end latency can vary."),
            "scalability": (5, "Consumers scale horizontally; the broker absorbs load spikes."),
            "maintainability": (3, "Loose coupling helps, but implicit flows are harder to follow."),
            "complexity": (4, "Broker operations, eventual consistency and harder debugging."),
            "fault_tolerance": (4, "Queued events survive consumer failures and can be retried."),
            "time_to_market": (3, "Needs a broker and event design before features flow."),
        },
    },
    {
        "key": "serverless",
        "name": "Serverless",
        "summary": "Application logic runs as managed, event-triggered functions; the cloud provider handles servers and scaling.",
        "pros": [
            "Automatic scaling, including down to zero",
            "Pay only for actual usage",
            "No servers to provision or patch",
        ],
        "cons": [
            "Cold starts add latency",
            "Vendor lock-in and provider limits (timeouts, memory)",
            "Local testing and debugging are harder",
            "Costs can grow quickly under sustained high load",
        ],
        "best_for": ["Spiky or unpredictable traffic", "Event processing and glue code", "Small teams without ops capacity"],
        "ratings": {
            "performance": (2, "Cold starts and per-invocation overhead add latency."),
            "scalability": (5, "The platform scales functions automatically with demand."),
            "maintainability": (3, "Small functions are simple, but many of them become hard to manage."),
            "complexity": (3, "No servers to run, but distributed functions and cloud configuration add complexity."),
            "fault_tolerance": (4, "Functions are isolated and the platform retries failed invocations."),
            "time_to_market": (4, "Managed infrastructure lets small teams ship quickly."),
        },
    },
]

PRESETS = [
    {
        "key": "balanced",
        "name": "Balanced",
        "description": "Equal weight on the four core criteria.",
        "weights": {"performance": 5, "scalability": 5, "maintainability": 5, "complexity": 5,
                    "fault_tolerance": 0, "time_to_market": 0},
    },
    {
        "key": "startup_mvp",
        "name": "Small team / MVP",
        "description": "Few developers and a tight deadline: favour simplicity and speed.",
        "weights": {"performance": 3, "scalability": 2, "maintainability": 5, "complexity": 9,
                    "fault_tolerance": 1, "time_to_market": 9},
    },
    {
        "key": "spiky_traffic",
        "name": "Spiky traffic",
        "description": "Usually quiet, with sharp peaks, e.g. course registration day.",
        "weights": {"performance": 5, "scalability": 10, "maintainability": 5, "complexity": 4,
                    "fault_tolerance": 7, "time_to_market": 3},
    },
    {
        "key": "high_scale",
        "name": "High scale",
        "description": "Large, fast-growing user base and multiple teams.",
        "weights": {"performance": 7, "scalability": 10, "maintainability": 5, "complexity": 2,
                    "fault_tolerance": 8, "time_to_market": 2},
    },
    {
        "key": "long_lived",
        "name": "Long-lived enterprise",
        "description": "Will be maintained for many years by changing teams.",
        "weights": {"performance": 4, "scalability": 5, "maintainability": 10, "complexity": 4,
                    "fault_tolerance": 6, "time_to_market": 2},
    },
]
