
# Enterprise Spark Engineering Series — Part 1

# Why Your Spark Job Is Slow: Understanding How Spark Actually Executes Your Code

> **Estimated Reading Time:** 12 minutes  
> **Target Audience:** Beginner to Intermediate Data Engineers  
> **Spark Version:** Spark 3.5+

---

## Who is this article for?

If you're beginning your journey with distributed systems or PySpark, this series is for you.

Many engineers learn Spark APIs without understanding what happens behind the scenes. This article focuses on building that mental model first.

---

## Why I Wrote This

Early in my career, during a production incident, I opened the Spark UI expecting to debug a single line of code.

Instead, I found dozens of stages, hundreds of tasks, and a web of execution that I couldn't explain.

That day made me realize I knew **how to write Spark**, but not **how Spark actually worked**.

This article is the explanation I wish someone had given me years ago.

---

> **Version Note**
>
> Throughout this series we'll use **Spark 3.5+**. Features such as Adaptive Query Execution (AQE) are assumed to be available.

---

# 1. Why Does Spark Exist?

Imagine processing a 100 GB CSV file using Pandas.

Sooner or later you'll run into memory limitations because one machine can only do so much.

Distributed computing solves this by splitting work across many machines.

Spark is the engine that coordinates all of them.

It consists of two major components:

- 🧠 **Driver** — Plans and coordinates execution.
- 💪 **Executors** — Perform the actual computation.

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                   ◈ Enterprise Engineering Blueprints                                    │
│                     Spark Engineering • Part 1                                           │
└──────────────────────────────────────────────────────────────────────────────────────────┘


                         Developer Machine
═══════════════════════════════════════════════════════════════════════════════════════════════

                  Python / PySpark Code
               ┌────────────────────────┐
               │ df.filter()            │
               │ df.groupBy()           │
               │ df.show()              │
               └────────────────────────┘
                           │
                           ▼
──────────────────────────────────────────────────────────────────────────────────────────────
                          DRIVER
──────────────────────────────────────────────────────────────────────────────────────────────

         ┌────────────────────────────────────────────┐
         │ 🧠 Spark Driver                            │
         │                                            │
         │ • Builds Logical Plan                      │
         │ • Runs Catalyst Optimizer                  │
         │ • Creates Physical Plan                    │
         │ • Schedules Tasks                          │
         └────────────────────────────────────────────┘

                           │
                           ▼

                     Logical Plan
                           │
                           ▼

                     Catalyst Optimizer
                           │
                           ▼

                     Physical Plan
                           │
                           ▼

                     DAG Scheduler
                           │
                           ▼

                     Task Scheduler

──────────────────────────────────────────────────────────────────────────────────────────────
                          CLUSTER
──────────────────────────────────────────────────────────────────────────────────────────────

      ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
      │ Executor 1   │     │ Executor 2   │     │ Executor 3   │
      │──────────────│     │──────────────│     │──────────────│
      │ Task 1       │     │ Task 4       │     │ Task 7       │
      │ Task 2       │     │ Task 5       │     │ Task 8       │
      │ Task 3       │     │ Task 6       │     │ Task 9       │
      └──────────────┘     └──────────────┘     └──────────────┘


═══════════════════════════════════════════════════════════════════════════════════════════════
```

---

# 2. Lazy Evaluation

When I first learned Spark, lazy evaluation genuinely annoyed me.

Coming from Pandas, I expected every statement to execute immediately.

Then I spent hours debugging a missing file that Spark never complained about.

The reason?

No Action had been triggered.

```python
# Transformations
df = spark.read.parquet("large_dataset.parquet")
df = df.filter(df.age > 30)
df = df.select("city", "salary")
df = df.groupBy("city").avg("salary")

# Action (execution starts here)
df.show()
```

💡 **Key Takeaway**

Spark records transformations but delays execution until an **Action** such as `.show()`, `.count()`, `.collect()` or `.write()` is invoked.

---

# 3. From Code to DAG

When an Action is called, the Driver now has enough information to build an optimized execution plan.

Catalyst analyzes the logical plan before generating a physical execution plan.

This optimization is one of the biggest reasons Spark scales well.

🧠 **Mental Model**

Think of the DAG as Spark's travel itinerary.

It plans the complete journey before moving any data.

```
Python Code -→ Logical Plan -→ Catalyst Optimizer -→ Physical Plan -→ Executors
```

---

# 4. Jobs → Stages → Tasks

Spark divides work into a hierarchy.

```
Action
   ↓
 Job
   ↓
Stage
   ↓
Task
   ↓
CPU Core
```

Every Action creates a Job.

Jobs are divided into Stages.

Stages are divided into Tasks.

Tasks execute on CPU cores.

### Narrow Transformations

Examples:

- filter()
- select()

No shuffle required.

### Wide Transformations

Examples:

- groupBy()
- join()

Require data movement across the cluster.

This data movement is called a **Shuffle**.

---

## Think Like an Engineer

Imagine:

- 64 CPU cores
- 2 TB of data
- Only 8 partitions

How many tasks can Spark create?

**Only 8.**

The remaining 56 CPU cores stay idle.

Understanding partitioning is therefore fundamental to Spark performance.

---

# 5. Reading the Spark UI

When debugging production pipelines, always follow the same drill-down.

```
Spark UI Home
   └── 1. Jobs Tab (Identify which Action is slow/stuck)
         └── 2. Stages Tab (Pinpoint the Stage with the ongest duration or Shuffle Read/Write)
               └── 3. Task Metrics (Check for Task Skew: Min,Median, and Max task runtimes)
```

If the maximum task runtime is dramatically higher than the median runtime, you've likely identified **data skew**.

![Image Description](..\images\job_img2.png)

---

# Why This Matters

Once you understand how Spark decomposes work, many production issues become much easier to reason about.

You can identify:

- Long-running stages
- Data skew
- Excessive shuffles
- Poor partitioning
- Inefficient joins

Instead of randomly changing Spark configurations, you'll know **why** a job is slow.

---

# Lessons from Production

Developers often leave `.show()` and `.count()` statements in production code after debugging.

Each Action creates a new Spark Job.

Multiple unnecessary Actions can significantly increase runtime because Spark may repeat upstream work.

Always remove debugging Actions before deploying.

---

# Try It Yourself

### Experiment 1

```python
df = spark.read.parquet("non_existent_file.parquet")
df = df.filter(df.age > 30)
```

Observe:

- No Spark Job appears.
- Spark may not even complain about the missing file.

---

### Experiment 2

```python
df.show()
```

Observe:

- One Job appears.
- Spark now attempts to access storage.

---

### Experiment 3

```python
df.show()
print(df.count())
```

Observe:

Two separate Spark Jobs appear.

---

# Key Takeaways

- Spark is a distributed execution engine.
- Transformations are lazy.
- Actions trigger execution.
- Catalyst optimizes before execution.
- Jobs are divided into Stages and Tasks.
- Shuffles define Stage boundaries.
- Spark UI should be your first debugging tool.

---

# Next in the Series

**Part 2 — Understanding Spark DAGs: Reading Execution Plans Like a Distributed Systems Engineer**

We'll dive into:

- Logical vs Physical Plans
- Catalyst Optimizer
- DAG Scheduler
- Reading DAG Visualizations
- Common misconceptions

---

## Resources

> GitHub Code: https://github.com/SudebKar/enterprise-spark-engineering-series

