from typing import TypedDict, List, Dict, Any

from langgraph.graph import StateGraph, START, END

from app.agents.rag_agent import RAGAgent
from app.agents.llm_agent import LLMAgent
from app.agents.task_allocation_agent import (
    EpsilonGreedyTaskAllocationAgent
)
from app.agents.monitoring_agent import monitoring_agent
from app.agents.progress_monitoring_agent import (
    ProgressMonitoringAgent
)
from app.agents.performance_agent import PerformanceAgent
from app.agents.decision_agent import decision_agent
from app.agents.action_executor_agent import action_executor_agent

class WorkManagementState(TypedDict, total=False):
    query: str

    document_id: int | None
    top_k: int

    task_id: int | None
    project_id: int | None
    employee_id: int | None

    attendance_consistency: float | None
    task_completion_timeliness: float | None
    peer_feedback_score: float | None
    stakeholder_feedback_sentiment: float | None
    task_delays: float | None
    punctuality_rate: float | None
    workload_balance: float | None

    action: str
    actions: List[str]

    retrieved_chunks: List[Dict[str, Any]]
    context: str

    agent_results: Dict[str, Any]

    decision_result: Dict[str, Any]

    action_execution_result: Dict[str, Any]

    response: str
    mode: str
    model: str | None

    _completed_nodes: List[str]


class LangGraphAgent:
    """
    LangGraph orchestration layer for the autonomous
    work management system.

    Existing agents:
        - Task Allocation Agent
        - Monitoring Agent
        - Progress Monitoring Agent
        - Performance Agent
        - RAG + LLM

    Decision layer:
        - Autonomous Decision Agent

    LangGraph performs orchestration.
    Existing agents perform their own algorithms.
    """

    def __init__(self, db):

        self.db = db

        # Do NOT instantiate MonitoringAgent here.
        # The existing project uses the module-level
        # monitoring_agent instance.
        self.graph = self._build_graph()

    # =========================================================
    # ROUTER
    # =========================================================

    def route_request(self, state):

        query = state["query"].lower().strip()

        actions = []

        # -----------------------------------------------------
        # Task Allocation
        # -----------------------------------------------------

        if (
            "allocate" in query
            or "allocation" in query
            or "assign task" in query
            or "assignment" in query
            or "reassign" in query
        ):
            actions.append("task_allocation")

        # -----------------------------------------------------
        # Monitoring
        # -----------------------------------------------------

        if (
            "monitor" in query
            or "risk" in query
            or "risks" in query
            or "anomaly" in query
            or "anomalies" in query
            or "overdue" in query
        ):
            actions.append("monitoring")

        # -----------------------------------------------------
        # Progress Monitoring
        # -----------------------------------------------------

        if (
            "progress" in query
            or "completion" in query
            or "bottleneck" in query
            or "deadline" in query
            or "project status" in query
        ):
            actions.append("progress_monitoring")

        # -----------------------------------------------------
        # Performance
        # -----------------------------------------------------

        if (
            "performance" in query
            or "employee performance" in query
            or "evaluate employee" in query
            or "evaluate performance" in query
        ):
            actions.append("performance")

        # -----------------------------------------------------
        # If no operational agent matches,
        # use RAG + LLM
        # -----------------------------------------------------

        if not actions:
            actions.append("rag_llm")

        # Remove duplicates while preserving order
        actions = list(dict.fromkeys(actions))

        state["actions"] = actions

        # Backward compatibility
        state["action"] = actions[0]

        return state

    # =========================================================
    # TASK ALLOCATION
    # =========================================================

    def task_allocation_node(self, state):

        task_id = state.get("task_id")

        if task_id is None:

            raise ValueError(
                "task_id is required for task allocation."
            )

        agent = EpsilonGreedyTaskAllocationAgent(
            epsilon=0.15
        )

        result = agent.allocate_task(
            self.db,
            task_id
        )

        agent_results = state.get(
            "agent_results",
            {}
        )

        agent_results["task_allocation"] = result

        state["agent_results"] = agent_results

        return state

    # =========================================================
    # MONITORING
    # =========================================================

    def monitoring_node(self, state):

        # IMPORTANT:
        # This is the ORIGINAL working call.
        # monitoring_agent already exists as the
        # project-level agent instance.

        result = monitoring_agent.monitor_tasks(
            self.db
        )

        agent_results = state.get(
            "agent_results",
            {}
        )

        agent_results["monitoring"] = result

        state["agent_results"] = agent_results

        return state

    # =========================================================
    # PROGRESS MONITORING
    # =========================================================

    def progress_monitoring_node(self, state):

        project_id = state.get("project_id")

        if project_id is None:

            raise ValueError(
                "project_id is required for progress monitoring."
            )

        agent = ProgressMonitoringAgent(
            self.db
        )

        result = agent.monitor_project(
            project_id
        )

        agent_results = state.get(
            "agent_results",
            {}
        )

        agent_results["progress_monitoring"] = result

        state["agent_results"] = agent_results

        return state

    # =========================================================
    # PERFORMANCE
    # =========================================================

    def performance_node(self, state):

        employee_id = state.get("employee_id")

        if employee_id is None:

            raise ValueError(
                "employee_id is required for performance evaluation."
            )

        feature_values = {

            "attendance_consistency":
                state.get("attendance_consistency"),

            "task_completion_timeliness":
                state.get("task_completion_timeliness"),

            "peer_feedback_score":
                state.get("peer_feedback_score"),

            "stakeholder_feedback_sentiment":
                state.get("stakeholder_feedback_sentiment"),

            "task_delays":
                state.get("task_delays"),

            "punctuality_rate":
                state.get("punctuality_rate"),

            "workload_balance":
                state.get("workload_balance"),
        }

        missing_features = [
            name
            for name, value in feature_values.items()
            if value is None
        ]

        if missing_features:

            raise ValueError(
                "Missing performance input values: "
                f"{missing_features}"
            )

        agent = PerformanceAgent()

        result = agent.predict(
            feature_values
        )

        # Preserve the actual employee/project context
        # without changing the Performance Agent itself.

        result["employee_id"] = employee_id

        if state.get("project_id") is not None:
            result["project_id"] = state.get(
                "project_id"
            )

        agent_results = state.get(
            "agent_results",
            {}
        )

        agent_results["performance"] = result

        state["agent_results"] = agent_results

        return state

    # =========================================================
    # DECISION AGENT
    # =========================================================

    def decision_node(self, state):

        agent_results = state.get(
            "agent_results",
            {}
        )

        result = decision_agent.make_decision(
            agent_results
        )

        state["decision_result"] = result

        return state

        # =========================================================
    # ACTION EXECUTOR AGENT
    # =========================================================

    def action_executor_node(self, state):
        decision_result = state.get(
            "decision_result",
            {}
        )

        agent_results = state.get(
            "agent_results",
            {}
        )

        result = action_executor_agent.execute(
            decision_result,
            db=self.db,
            agent_results=agent_results,
        )

        state["action_execution_result"] = result

        return state

    # =========================================================
    # RAG RETRIEVAL
    # =========================================================

    def retrieve_node(self, state):

        # RAGAgent requires the database session.
        rag_agent = RAGAgent(
            self.db
        )

        retrieved_chunks = (
            rag_agent.retrieve_relevant_chunks(
                query=state["query"],
                document_id=state.get(
                    "document_id"
                ),
                top_k=state.get(
                    "top_k",
                    5
                )
            )
        )

        state["retrieved_chunks"] = (
            retrieved_chunks
        )

        return state

    # =========================================================
    # CONTEXT PREPARATION
    # =========================================================

    def context_node(self, state):

        retrieved_chunks = state.get(
            "retrieved_chunks",
            []
        )

        if not retrieved_chunks:

            state["context"] = ""

            return state

        context_parts = []

        for chunk in retrieved_chunks:

            context_parts.append(
                f"[Chunk {chunk['chunk_index']}]\n"
                f"{chunk['chunk_text']}"
            )

        state["context"] = (
            "\n\n".join(context_parts)
        )

        return state

    # =========================================================
    # LLM
    # =========================================================

    def llm_node(self, state):

        retrieved_chunks = state.get(
            "retrieved_chunks",
            []
        )

        if not retrieved_chunks:

            state["response"] = (
                "No relevant information was found "
                "in the local RAG knowledge base."
            )

            state["mode"] = (
                "no_relevant_information"
            )

            state["model"] = None

            return state

        try:

            llm_agent = LLMAgent(
                timeout_ms=10000
            )

            response = (
                llm_agent.generate_response(
                    query=state["query"],
                    context=state.get(
                        "context",
                        ""
                    )
                )
            )

            state["response"] = response

            state["mode"] = "llm_success"

            state["model"] = (
                llm_agent.MODEL_NAME
            )

        except Exception as e:

            error_message = str(e)

            if (
                "400" in error_message
                or "503" in error_message
                or "UNAVAILABLE" in error_message
                or "504" in error_message
                or "DEADLINE_EXCEEDED"
                in error_message
                or "timeout"
                in error_message.lower()
                or "timed out"
                in error_message.lower()
            ):

                state["response"] = (
                    "The local Ollama model is currently unavailable. "
                    "Displaying the most relevant "
                    "information retrieved from the "
                    "local RAG knowledge base.\n\n"
                    + state.get("context", "")
                )

                state["mode"] = (
                    "offline_rag_fallback"
                )

                state["model"] = None

            else:

                raise

        return state

    # =========================================================
    # FINAL RESPONSE
    # =========================================================

    def final_response_node(self, state):

        agent_results = state.get(
            "agent_results",
            {}
        )

        decision_result = state.get(
            "decision_result",
            {}
        )

        response_parts = []

        # -----------------------------------------------------
        # Task Allocation
        # -----------------------------------------------------

        if "task_allocation" in agent_results:

            response_parts.append(
                "Task allocation completed successfully."
            )

        # -----------------------------------------------------
        # Monitoring
        # -----------------------------------------------------

        if "monitoring" in agent_results:

            monitoring_result = (
                agent_results["monitoring"]
            )

            risks = monitoring_result.get(
                "tasks_with_risks",
                0
            )

            anomalies = monitoring_result.get(
                "statistical_anomalies",
                0
            )

            response_parts.append(
                "Task monitoring completed: "
                f"{risks} risk(s) detected and "
                f"{anomalies} statistical anomalie(s) detected."
            )

        # -----------------------------------------------------
        # Progress Monitoring
        # -----------------------------------------------------

        if "progress_monitoring" in agent_results:

            progress_result = (
                agent_results[
                    "progress_monitoring"
                ]
            )

            progress = progress_result.get(
                "progress",
                {}
            )

            completion = progress.get(
                "completion_percentage",
                progress_result.get(
                    "completion_percentage",
                    0
                )
            )

            response_parts.append(
                "Project progress: "
                f"{completion}% completed."
            )

        # -----------------------------------------------------
        # Performance
        # -----------------------------------------------------

        if "performance" in agent_results:

            performance_result = (
                agent_results["performance"]
            )

            predicted = performance_result.get(
                "predicted_performance"
            )

            confidence = performance_result.get(
                "prediction_confidence"
            )

            if predicted:

                if confidence is not None:

                    response_parts.append(
                        "Employee performance evaluation "
                        "completed: "
                        f"Predicted performance = {predicted} "
                        f"(confidence: {confidence})."
                    )

                else:

                    response_parts.append(
                        "Employee performance evaluation "
                        "completed: "
                        f"Predicted performance = {predicted}."
                    )

        # -----------------------------------------------------
        # Autonomous Decision
        # -----------------------------------------------------

        if decision_result:

            decision = decision_result.get(
                "decision",
                "NO_ACTION"
            )

            priority = decision_result.get(
                "priority",
                "Low"
            )

            response_parts.append(
                "Autonomous decision: "
                f"{decision} "
                f"(Priority: {priority})."
            )

            recommended_actions = (
                decision_result.get(
                    "recommended_actions",
                    []
                )
            )

            if recommended_actions:

                response_parts.append(
                    "Recommended actions: "
                    + " ".join(
                        f"{index}. {action}"
                        for index, action
                        in enumerate(
                            recommended_actions,
                            start=1
                        )
                    )
                )
        # -----------------------------------------------------
        # Action Executor
        # -----------------------------------------------------

        action_execution_result = state.get(
            "action_execution_result",
            {}
        )

        if action_execution_result:

            execution_status = action_execution_result.get(
                "execution_status",
                "UNKNOWN"
            )

            action_count = action_execution_result.get(
                "action_count",
                0
            )

            response_parts.append(
                "Action Executor: "
                f"{execution_status} - "
                f"{action_count} action(s) planned."
            )
        # -----------------------------------------------------
        # Set final response
        # -----------------------------------------------------

        if response_parts:

            state["response"] = " ".join(
                response_parts
            )

            if decision_result:

                state["mode"] = (
                    "multi_agent_with_decision"
                )

            elif len(agent_results) > 1:

                state["mode"] = (
                    "multi_agent"
                )

            else:

                actions = state.get(
                    "actions",
                    []
                )

                state["mode"] = (
                    actions[0]
                    if actions
                    else "operational"
                )

            state["model"] = None

        return state

    # =========================================================
    # GRAPH
    # =========================================================

    def _build_graph(self):

        workflow = StateGraph(
            WorkManagementState
        )

        # -----------------------------------------------------
        # Nodes
        # -----------------------------------------------------

        workflow.add_node(
            "route",
            self.route_request
        )

        workflow.add_node(
            "task_allocation",
            self.task_allocation_node
        )

        workflow.add_node(
            "monitoring",
            self.monitoring_node
        )

        workflow.add_node(
            "progress_monitoring",
            self.progress_monitoring_node
        )

        workflow.add_node(
            "performance",
            self.performance_node
        )

        workflow.add_node(
            "decision",
            self.decision_node
        )

        workflow.add_node(
            "action_executor",
            self.action_executor_node
        )

        workflow.add_node(
            "retrieve",
            self.retrieve_node
        )

        workflow.add_node(
            "prepare_context",
            self.context_node
        )

        workflow.add_node(
            "generate_response",
            self.llm_node
        )

        workflow.add_node(
            "final_response",
            self.final_response_node
        )

        # -----------------------------------------------------
        # Completion marker nodes
        # -----------------------------------------------------

        def mark_task_allocation_complete(state):

            completed = state.get(
                "_completed_nodes",
                []
            )

            if "task_allocation" not in completed:

                completed.append(
                    "task_allocation"
                )

            state["_completed_nodes"] = completed

            return state

        def mark_monitoring_complete(state):

            completed = state.get(
                "_completed_nodes",
                []
            )

            if "monitoring" not in completed:

                completed.append(
                    "monitoring"
                )

            state["_completed_nodes"] = completed

            return state

        def mark_progress_complete(state):

            completed = state.get(
                "_completed_nodes",
                []
            )

            if "progress_monitoring" not in completed:

                completed.append(
                    "progress_monitoring"
                )

            state["_completed_nodes"] = completed

            return state

        def mark_performance_complete(state):

            completed = state.get(
                "_completed_nodes",
                []
            )

            if "performance" not in completed:

                completed.append(
                    "performance"
                )

            state["_completed_nodes"] = completed

            return state

        workflow.add_node(
            "mark_task_allocation_complete",
            mark_task_allocation_complete
        )

        workflow.add_node(
            "mark_monitoring_complete",
            mark_monitoring_complete
        )

        workflow.add_node(
            "mark_progress_complete",
            mark_progress_complete
        )

        workflow.add_node(
            "mark_performance_complete",
            mark_performance_complete
        )

        # -----------------------------------------------------
        # START
        # -----------------------------------------------------

        workflow.add_edge(
            START,
            "route"
        )

        # -----------------------------------------------------
        # ROUTER
        # -----------------------------------------------------

        workflow.add_conditional_edges(
            "route",
            lambda state: state["actions"][0],
            {
                "task_allocation":
                    "task_allocation",

                "monitoring":
                    "monitoring",

                "progress_monitoring":
                    "progress_monitoring",

                "performance":
                    "performance",

                "rag_llm":
                    "retrieve"
            }
        )

        # =====================================================
        # NEXT ROUTING FUNCTIONS
        # =====================================================

        def next_after_task(state):

            actions = state.get(
                "actions",
                []
            )

            completed = state.get(
                "_completed_nodes",
                []
            )

            if (
                "monitoring" in actions
                and "monitoring" not in completed
            ):

                return "monitoring"

            if (
                "progress_monitoring" in actions
                and "progress_monitoring"
                not in completed
            ):

                return "progress_monitoring"

            if (
                "performance" in actions
                and "performance" not in completed
            ):

                return "performance"

            return "decision"

        def next_after_monitoring(state):

            actions = state.get(
                "actions",
                []
            )

            completed = state.get(
                "_completed_nodes",
                []
            )

            if (
                "progress_monitoring" in actions
                and "progress_monitoring"
                not in completed
            ):

                return "progress_monitoring"

            if (
                "performance" in actions
                and "performance" not in completed
            ):

                return "performance"

            return "decision"

        def next_after_progress(state):

            actions = state.get(
                "actions",
                []
            )

            completed = state.get(
                "_completed_nodes",
                []
            )

            if (
                "performance" in actions
                and "performance" not in completed
            ):

                return "performance"

            return "decision"

        def next_after_performance(state):

            return "decision"

        # =====================================================
        # TASK ALLOCATION
        # =====================================================

        workflow.add_edge(
            "task_allocation",
            "mark_task_allocation_complete"
        )

        workflow.add_conditional_edges(
            "mark_task_allocation_complete",
            next_after_task,
            {
                "monitoring":
                    "monitoring",

                "progress_monitoring":
                    "progress_monitoring",

                "performance":
                    "performance",

                "decision":
                    "decision"
            }
        )

        # =====================================================
        # MONITORING
        # =====================================================

        workflow.add_edge(
            "monitoring",
            "mark_monitoring_complete"
        )

        workflow.add_conditional_edges(
            "mark_monitoring_complete",
            next_after_monitoring,
            {
                "progress_monitoring":
                    "progress_monitoring",

                "performance":
                    "performance",

                "decision":
                    "decision"
            }
        )

        # =====================================================
        # PROGRESS MONITORING
        # =====================================================

        workflow.add_edge(
            "progress_monitoring",
            "mark_progress_complete"
        )

        workflow.add_conditional_edges(
            "mark_progress_complete",
            next_after_progress,
            {
                "performance":
                    "performance",

                "decision":
                    "decision"
            }
        )

        # =====================================================
        # PERFORMANCE
        # =====================================================

        workflow.add_edge(
            "performance",
            "mark_performance_complete"
        )

        workflow.add_conditional_edges(
            "mark_performance_complete",
            next_after_performance,
            {
                "decision":
                    "decision"
            }
        )

        # =====================================================
        # DECISION
        # =====================================================

        workflow.add_edge(
            "decision",
            "action_executor"
        )

        workflow.add_edge(
            "action_executor",
            "final_response"
        )

        # =====================================================
        # RAG
        # =====================================================

        workflow.add_edge(
            "retrieve",
            "prepare_context"
        )

        workflow.add_edge(
            "prepare_context",
            "generate_response"
        )

        workflow.add_edge(
            "generate_response",
            END
        )

        # =====================================================
        # FINAL OPERATIONAL RESPONSE
        # =====================================================

        workflow.add_edge(
            "final_response",
            END
        )

        return workflow.compile()

    # =========================================================
    # PUBLIC RUN METHOD
    # =========================================================

    def run(
        self,
        query,
        document_id=None,
        top_k=5,
        task_id=None,
        project_id=None,
        employee_id=None,
        attendance_consistency=None,
        task_completion_timeliness=None,
        peer_feedback_score=None,
        stakeholder_feedback_sentiment=None,
        task_delays=None,
        punctuality_rate=None,
        workload_balance=None
    ):

        if not query or not query.strip():

            raise ValueError(
                "Query cannot be empty."
            )

        initial_state = {

            "query": query,

            "document_id":
                document_id,

            "top_k":
                top_k,

            "task_id":
                task_id,

            "project_id":
                project_id,

            "employee_id":
                employee_id,

            "attendance_consistency":
                attendance_consistency,

            "task_completion_timeliness":
                task_completion_timeliness,

            "peer_feedback_score":
                peer_feedback_score,

            "stakeholder_feedback_sentiment":
                stakeholder_feedback_sentiment,

            "task_delays":
                task_delays,

            "punctuality_rate":
                punctuality_rate,

            "workload_balance":
                workload_balance,

            "agent_results": {},

            "decision_result": {},

            "action_execution_result": {},

            "_completed_nodes": []
        }

        return self.graph.invoke(
            initial_state
        )