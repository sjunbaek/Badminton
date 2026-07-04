import itertools
import random
from datetime import datetime  # 날짜 자동 반영을 위한 라이브러리 추가
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse

app = FastAPI()

def generate_badminton_schedule(player_count, total_rounds, num_courts=2):
    players = [f"선수{i}" for i in range(1, player_count + 1)]
    
    if len(players) < 4:
        return [], [], {}

    actual_courts = num_courts if len(players) >= 8 else 1
    
    play_count = {p: 0 for p in players}
    resting_count = {p: 0 for p in players}
    partner_matrix = {p: {other: 0 for other in players if other != p} for p in players}
    
    schedule = []
    
    for round_idx in range(1, total_rounds + 1):
        round_matches = []
        used_this_round = set()
        
        for court in range(actual_courts):
            available_players = [p for p in players if p not in used_this_round]
            if len(available_players) < 4:
                break
                
            available_players.sort(key=lambda p: play_count[p])
            
            best_match = None
            min_score = float('inf')
            
            pool_size = min(len(available_players), 10)
            candidates = list(itertools.combinations(available_players[:pool_size], 4))
            random.shuffle(candidates)
            
            for team4 in candidates:
                p1, p2, p3, p4 = team4
                pairings = [((p1, p2), (p3, p4)), ((p1, p3), (p2, p4)), ((p1, p4), (p2, p3))]
                
                for t1, t2 in pairings:
                    p1_count = partner_matrix[t1[0]][t1[1]]
                    p2_count = partner_matrix[t2[0]][t2[1]]
                    
                    partner_score = (p1_count ** 2) * 50 + (p2_count ** 2) * 50
                    play_score = sum(play_count[p] for p in t1 + t2) * 5
                    
                    total_score = partner_score + play_score
                    
                    if total_score < min_score:
                        min_score = total_score
                        best_match = (t1, t2)
            
            if best_match:
                t1, t2 = best_match
                round_matches.append({
                    "court": court + 1,
                    "teamA": f"{t1[0]}, {t1[1]}",
                    "teamB": f"{t2[0]}, {t2[1]}"
                })
                for p in t1 + t2:
                    play_count[p] += 1
                    used_this_round.add(p)
                
                partner_matrix[t1[0]][t1[1]] += 1
                partner_matrix[t1[1]][t1[0]] += 1
                partner_matrix[t2[0]][t2[1]] += 1
                partner_matrix[t2[1]][t2[0]] += 1
        
        if not round_matches:
            break
            
        resting = [p for p in players if p not in used_this_round]
        for p in resting:
            resting_count[p] += 1
        
        schedule.append({
            "round": round_idx,
            "matches": round_matches,
            "resting": ", ".join(resting) if resting else "없음"
        })
        
    stats_summary = []
    for p in players:
        stats_summary.append({
            "name": p,
            "played": play_count[p],
            "rested": resting_count[p]
        })
        
    return schedule, stats_summary, partner_matrix

# 상단 타이틀 구조가 변경된 HTML 템플릿
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>서부클럽 환상 D조 대진표</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css">
    <style>
        body { padding: 30px; background-color: #f8f9fa; }
        .container { max-width: 1000px; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .match-card { background: #eef2f7; border-left: 5px solid #0d6efd; padding: 10px; margin-bottom: 10px; border-radius: 4px; }
        .table-matrix th, .table-matrix td { text-align: center; vertical-align: middle; }
        .validation-section { background-color: #fff3cd; border: 1px solid #ffe69c; border-radius: 8px; padding: 20px; margin-top: 40px; }
        .title-area { text-align: center; margin-bottom: 35px; }
        .subtitle-date { color: #6c757d; font-size: 1.25rem; font-weight: 500; margin-top: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="title-area">
            <h1 class="display-5 fw-bold text-primary">🏸 서부클럽 환상 D조</h1>
            <div class="subtitle-date">📅 {{ current_date }} 대진표</div>
        </div>
        
        <form method="post" class="mb-5">
            <div class="row">
                <div class="col-md-6 mb-3">
                    <label for="player_count" class="form-label"><strong>참가 선수 수 (2명 ~ 11명)</strong></label>
                    <input type="number" class="form-control" id="player_count" name="player_count" 
                           min="2" max="11" value="{{ player_count if player_count else 8 }}" required>
                    <div class="form-text">선수 이름은 '선수1, 선수2...' 형태로 자동 생성됩니다.</div>
                </div>
                <div class="col-md-6 mb-3">
                    <label for="total_rounds" class="form-label"><strong>진행할 총 라운드 수</strong></label>
                    <input type="number" class="form-control" id="total_rounds" name="total_rounds" 
                           min="1" max="50" value="{{ total_rounds if total_rounds else 10 }}" required>
                    <div class="form-text">경기를 몇 라운드까지 진행할지 설정합니다.</div>
                </div>
            </div>
            <button type="submit" class="btn btn-primary w-100">대진표 생성 및 데이터 검증하기</button>
        </form>

        {% if error %}
            <div class="alert alert-danger">{{ error }}</div>
        {% endif %}

        {% if schedule %}
            <h3 class="mb-3 text-secondary">📅 생성된 대진 일정 (총 {{ schedule|length }}라운드)</h3>
            {% for round in schedule %}
                <div class="card mb-4 shadow-sm">
                    <div class="card-header bg-dark text-white d-flex justify-content-between align-items-center">
                        <h5 class="m-0">📍 라운드 {{ round.round }}</h5>
                        <span class="badge bg-warning text-dark">휴식: {{ round.resting }}</span>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            {% for match in round.matches %}
                                <div class="col-md-6">
                                    <div class="match-card">
                                        <h6 class="text-primary">코트 {{ match.court }}</h6>
                                        <div class="d-flex justify-content-between align-items-center mt-2">
                                            <span class="fw-bold">{{ match.teamA }}</span>
                                            <span class="text-muted font-monospace">VS</span>
                                            <span class="fw-bold">{{ match.teamB }}</span>
                                        </div>
                                    </div>
                                </div>
                            {% endfor %}
                        </div>
                    </div>
                </div>
            {% endfor %}

            <div class="validation-section">
                <h4 class="text-warning-emphasis mb-3">🛡️ 대진표 규칙 검증 (Validation)</h4>
                <p class="text-muted small">설정한 라운드 동안 모든 선수가 균등하게 참여하고 파트너를 맺었는지 확인합니다.</p>
                
                <div class="row">
                    <div class="col-md-5 mb-4">
                        <h5 class="h6 text-secondary-emphasis">📊 1. 선수별 출전 및 휴식 횟수</h5>
                        <table class="table table-sm table-bordered bg-white">
                            <thead class="table-light">
                                <tr>
                                    <th>선수명</th>
                                    <th>출전 횟수</th>
                                    <th>휴식 횟수</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for stat in stats_summary %}
                                <tr>
                                    <td class="fw-bold">{{ stat.name }}</td>
                                    <td><span class="badge bg-success">{{ stat.played }}회</span></td>
                                    <td><span class="badge bg-secondary">{{ stat.rested }}회</span></td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>

                    <div class="col-md-7 mb-4">
                        <h5 class="h6 text-secondary-emphasis">🤝 2. 파트너 매칭 매트릭스 (함께 팀을 한 횟수)</h5>
                        <table class="table table-sm table-bordered bg-white table-matrix">
                            <thead class="table-light">
                                <tr>
                                    <th>-</th>
                                    {% for stat in stats_summary %}
                                        <th>{{ stat.name }}</th>
                                    {% endfor %}
                                </tr>
                            </thead>
                            <tbody>
                                {% for p1 in stats_summary %}
                                <tr>
                                    <td class="table-light fw-bold">{{ p1.name }}</td>
                                    {% for p2 in stats_summary %}
                                        <td>
                                            {% if p1.name == p2.name %}
                                                <span class="text-muted">-</span>
                                            {% else %}
                                                {{ partner_matrix[p1.name][p2.name] }}
                                            {% endif %}
                                        </td>
                                    {% endfor %}
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        {% endif %}
    </div>
</body>
</html>
"""

# 오늘 날짜를 "X월 X일" 혹은 "X년 X월 X일" 형태로 포맷팅하는 함수
def get_current_date_string():
    now = datetime.now()
    return f"{now.year}년 {now.month}월 {now.day}일"

@app.get("/", response_class=HTMLResponse)
async def index():
    from jinja2 import Template
    return Template(HTML_TEMPLATE).render(current_date=get_current_date_string())

@app.post("/", response_class=HTMLResponse)
async def generate(player_count: int = Form(...), total_rounds: int = Form(...)):
    from jinja2 import Template
    
    current_date = get_current_date_string()
    
    if player_count < 2 or player_count > 11:
        return Template(HTML_TEMPLATE).render(error="선수 인원은 2명에서 11명 사이여야 합니다.", player_count=player_count, total_rounds=total_rounds, current_date=current_date)
    
    if player_count < 4:
        return Template(HTML_TEMPLATE).render(error="복식 경기를 생성하려면 최소 4명의 선수가 필요합니다.", player_count=player_count, total_rounds=total_rounds, current_date=current_date)
    
    schedule, stats_summary, partner_matrix = generate_badminton_schedule(player_count, total_rounds)
    
    return Template(HTML_TEMPLATE).render(
        schedule=schedule, 
        stats_summary=stats_summary, 
        partner_matrix=partner_matrix, 
        player_count=player_count,
        total_rounds=total_rounds,
        current_date=current_date  # 템플릿에 날짜 전달
    )