from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.models.agent_activity import AgentActivity

router=APIRouter(prefix="/agent-decisions",tags=["AI Decision History"])

@router.get("/")
def decisions(db:Session=Depends(get_db)):
    rows=db.query(AgentActivity).filter(AgentActivity.activity_type.in_(["task_allocation","task_reallocation","risk_analysis","autonomous_reallocation","reallocation_failed"])).order_by(AgentActivity.created_at.desc()).limit(200).all()
    return [{"id":r.id,"agent_name":r.agent_name,"activity_type":r.activity_type,"description":r.description,"task_id":r.task_id,"employee_id":r.employee_id,"project_id":r.project_id,"decision":(r.activity_result or {}).get("decision"),"reason":(r.activity_result or {}).get("reason_context") or (r.activity_result or {}).get("reason"),"score_breakdown":(r.activity_result or {}).get("score_breakdown"),"candidate_scores":(r.activity_result or {}).get("candidate_scores"),"created_at":r.created_at} for r in rows]
