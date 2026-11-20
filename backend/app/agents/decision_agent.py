from typing import Dict, Any, List


class AutonomousDecisionAgent:
    """
    Autonomous Decision Agent

    Consumes the outputs of the existing work-management agents:
    - Monitoring Agent
    - Progress Monitoring Agent
    - Performance Agent

    Produces a structured autonomous decision.

    This agent DOES NOT directly modify the database.
    It only decides what action should be considered.
    """

    AGENT_NAME = "Autonomous Decision Agent"
    MODEL_VERSION = "Decision-Rules-1.0"

    def make_decision(self, agent_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze existing agent results and determine the next recommended action.
        """

        monitoring = agent_results.get("monitoring", {})
        progress = agent_results.get("progress_monitoring", {})
        performance = agent_results.get("performance", {})

        reasons: List[str] = []
        recommended_actions: List[str] = []
        source_agents: List[str] = []

        priority = "Low"
        decision = "NO_ACTION"

        # ---------------------------------------------------------
        # 1. MONITORING ANALYSIS
        # ---------------------------------------------------------

        monitoring_available = bool(monitoring)

        if monitoring_available:
            source_agents.append("Monitoring Agent")

        total_risks = monitoring.get("tasks_with_risks", 0)
        total_anomalies = monitoring.get("statistical_anomalies", 0)

        if total_risks > 0:
            reasons.append(
                f"Monitoring Agent detected {total_risks} task risk(s)."
            )

            if priority == "Low":
                priority = "Medium"

        if total_anomalies > 0:
            reasons.append(
                f"Monitoring Agent detected {total_anomalies} statistical anomaly(ies)."
            )

            if priority == "Low":
                priority = "Medium"

        # ---------------------------------------------------------
        # 2. PROGRESS ANALYSIS
        # ---------------------------------------------------------

        progress_available = bool(progress)

        if progress_available:
            source_agents.append("Progress Monitoring Agent")

        progress_data = progress.get(
            "progress",
            {}
        )

        completion_percentage = progress_data.get(
            "completion_percentage",
            progress.get(
                "completion_percentage",
                progress.get("completion", 0)
            )
        )

        bottlenecks = progress.get("bottlenecks", [])

        deadline_risk = progress.get(
            "deadline_risk",
            progress.get("deadline_risk_level", "Unknown")
        )

        if bottlenecks:
            reasons.append(
                f"Progress Monitoring Agent identified "
                f"{len(bottlenecks)} bottleneck task(s)."
            )

            if priority == "Low":
                priority = "Medium"

        if isinstance(deadline_risk, str):
            deadline_risk_upper = deadline_risk.upper()

            if deadline_risk_upper == "HIGH":
                priority = "High"
                reasons.append(
                    "The project has a high deadline risk."
                )

            elif deadline_risk_upper == "MEDIUM":
                if priority != "High":
                    priority = "Medium"

                reasons.append(
                    "The project has a medium deadline risk."
                )

        # ---------------------------------------------------------
        # 3. PERFORMANCE ANALYSIS
        # ---------------------------------------------------------

        performance_available = bool(performance)

        if performance_available:
            source_agents.append("Performance Agent")

        predicted_performance = performance.get(
            "predicted_performance",
            performance.get("prediction")
        )

        if predicted_performance:
            if predicted_performance == "Needs Improvement":
                priority = "High"
                reasons.append(
                    "Performance Agent predicted that the employee "
                    "needs improvement."
                )

            elif predicted_performance == "Satisfactory":
                reasons.append(
                    "Performance Agent predicted satisfactory performance."
                )

            elif predicted_performance == "Excellent":
                reasons.append(
                    "Performance Agent predicted excellent performance."
                )

        # ---------------------------------------------------------
        # 4. AUTONOMOUS DECISION LOGIC
        # ---------------------------------------------------------

        # High-priority intervention
        if predicted_performance == "Needs Improvement":
            decision = "PERFORMANCE_INTERVENTION"

            recommended_actions.append(
                "Review employee performance factors."
            )

            recommended_actions.append(
                "Monitor task completion and workload closely."
            )

        # Risk + bottleneck combination
        elif total_risks > 0 and bottlenecks:
            decision = "TASK_INTERVENTION"

            recommended_actions.append(
                "Review the identified high-risk bottleneck task(s)."
            )

            recommended_actions.append(
                "Consider task reassignment using the Task Allocation Agent."
            )

            recommended_actions.append(
                "Continue monitoring the affected task(s)."
            )

        # Deadline risk
        elif isinstance(deadline_risk, str) and deadline_risk.upper() == "HIGH":
            decision = "DEADLINE_INTERVENTION"

            recommended_actions.append(
                "Prioritize tasks contributing to the deadline risk."
            )

            recommended_actions.append(
                "Review workload distribution."
            )

            recommended_actions.append(
                "Consider task reassignment if required."
            )

        # Individual risks/anomalies
        elif total_risks > 0 or total_anomalies > 0:
            decision = "ENHANCED_MONITORING"

            recommended_actions.append(
                "Continue monitoring the identified task risks."
            )

            recommended_actions.append(
                "Review anomalous task behaviour."
            )

        # Bottlenecks without direct risk
        elif bottlenecks:
            decision = "PRIORITIZE_BOTTLENECKS"

            recommended_actions.append(
                "Prioritize the identified bottleneck task(s)."
            )

            recommended_actions.append(
                "Monitor progress until bottlenecks are resolved."
            )

        # No intervention required
        else:
            decision = "NO_ACTION"

            recommended_actions.append(
                "Continue normal project monitoring."
            )

        # ---------------------------------------------------------
        # 5. FALLBACK REASON
        # ---------------------------------------------------------

        if not reasons:
            reasons.append(
                "No significant risk, bottleneck, deadline, or performance "
                "issue was identified by the available agents."
            )

        # Remove duplicate source agents while preserving order
        source_agents = list(dict.fromkeys(source_agents))

        # ---------------------------------------------------------
        # 6. FINAL STRUCTURED RESULT
        # ---------------------------------------------------------

        return {
            "agent": self.AGENT_NAME,
            "model_version": self.MODEL_VERSION,
            "decision": decision,
            "priority": priority,
            "reasons": reasons,
            "recommended_actions": recommended_actions,
            "source_agents": source_agents,
            "analysis_summary": {
                "risks_detected": total_risks,
                "anomalies_detected": total_anomalies,
                "bottlenecks_detected": len(bottlenecks),
                "completion_percentage": completion_percentage,
                "deadline_risk": deadline_risk,
                "predicted_performance": predicted_performance,
            },
        }


# Global instance
decision_agent = AutonomousDecisionAgent()