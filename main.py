import pygame
import mysql.connector
from datetime import date, datetime
import sys, math
from collections import defaultdict
import numpy as np
from scipy import stats

DB_CONFIG = {'host': 'localhost', 'user': 'root', 'password': 'Sashank@03', 'database': 'expensetracker'}

class DB:
    def __init__(self, cfg):
        self.conn = mysql.connector.connect(**cfg)
        self.cursor = self.conn.cursor()
    
    def execute(self, query, params=(), fetch=False):
        try:
            self.cursor.execute(query, params)
            if not fetch: self.conn.commit()
            return True, (self.cursor.fetchall() if fetch else 'Success')
        except Exception as e:
            return False, str(e)
    
    def insert_transaction(self, id_, amt, cat, date, des):
        return self.execute("INSERT INTO transactions (id, amount, category, expense_date, des) VALUES (%s, %s, %s, %s, %s)", (id_, amt, cat, date, des))
    
    def delete_transaction(self, id_): return self.execute("DELETE FROM transactions WHERE id = %s", (id_,))
    def update_amount(self, id_, amt): return self.execute("UPDATE transactions SET amount = %s WHERE id = %s", (amt, id_))
    def fetch_all(self): return self.execute("SELECT * FROM transactions ORDER BY expense_date DESC", fetch=True)
    def fetch_by_category(self, cat): return self.execute("SELECT * FROM transactions WHERE category = %s ORDER BY expense_date DESC", (cat,), fetch=True)

def detect_anomalies(rows, k=2):
    if len(rows) < 3: return []
    cat_data = defaultdict(list)
    for r in rows: cat_data[r[2]].append((r, float(r[1])))
    anom = []
    for cat, data in cat_data.items():
        if len(data) < 3: continue
        amts = [a for _, a in data]
        mean, std = np.mean(amts), np.std(amts)
        if std == 0: continue
        for t, a in data:
            dev, z = abs(a - mean), (abs(a - mean) / std if std > 0 else 0)
            if dev > k * std: anom.append({'transaction': t, 'category': cat, 'amount': a, 'mean': mean, 'std': std, 'z_score': z, 'deviation': dev})
    return sorted(anom, key=lambda x: x['z_score'], reverse=True)

def predict_monthly_expenses(rows):
    if len(rows) < 2: return {}
    cat_monthly = defaultdict(lambda: defaultdict(float))
    for r in rows:
        exp_date = datetime.strptime(r[3], '%Y-%m-%d').date() if isinstance(r[3], str) else r[3]
        cat_monthly[r[2]][(exp_date.year, exp_date.month)] += float(r[1])
    preds = {}
    for cat, monthly in cat_monthly.items():
        if len(monthly) < 2: continue
        sorted_m = sorted(monthly.items())
        X, y = np.array(range(len(sorted_m))), np.array([a for _, a in sorted_m])
        slope, intercept, r_val, _, _ = stats.linregress(X, y)
        pred = max(0, slope * len(sorted_m) + intercept)
        preds[cat] = {'predicted': pred, 'trend': 'increasing' if slope > 0 else 'decreasing', 'confidence': r_val ** 2, 'last_3_months_avg': np.mean(y[-3:]) if len(y) >= 3 else np.mean(y)}
    return preds

pygame.init()
FONT_T, FONT_ST, FONT, FONT_S, FONT_XS = [pygame.font.SysFont('Arial', s, bold=(i==0)) for i, s in enumerate([28, 18, 16, 14, 12])]
W, H = 1200, 750
SCREEN = pygame.display.set_mode((W, H))
pygame.display.set_caption('Expense Tracker - ML Enhanced')
CLOCK = pygame.time.Clock()

BG, WHITE, BLACK = (248, 249, 250), (255, 255, 255), (33, 37, 41)
GREY_L, GREY, GREY_D = (233, 236, 239), (173, 181, 189), (108, 117, 125)
PRIMARY, PRIMARY_H, SUCCESS, DANGER, WARNING = (13, 110, 253), (11, 94, 215), (25, 135, 84), (220, 53, 69), (255, 193, 7)
PIE_COLORS = [(255, 99, 132), (54, 162, 235), (255, 206, 86), (75, 192, 192), (153, 102, 255), (255, 159, 64), (46, 204, 113), (231, 76, 60), (52, 152, 219), (241, 196, 15), (155, 89, 182), (26, 188, 156)]

class Button:
    def __init__(self, rect, text, color=PRIMARY, hc=PRIMARY_H):
        self.rect, self.text, self.color, self.hc, self.hovered = pygame.Rect(rect), text, color, hc, False
    def draw(self, surf):
        pygame.draw.rect(surf, self.hc if self.hovered else self.color, self.rect, border_radius=8)
        surf.blit(FONT.render(self.text, True, WHITE), FONT.render(self.text, True, WHITE).get_rect(center=self.rect.center))
    def is_clicked(self, pos): return self.rect.collidepoint(pos)
    def update_hover(self, pos): self.hovered = self.rect.collidepoint(pos)

class InputBox:
    def __init__(self, x, y, w, h, label='', placeholder=''):
        self.rect, self.label, self.placeholder, self.text, self.active = pygame.Rect(x, y, w, h), label, placeholder, '', False
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN: self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN: return self.text
            elif event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif event.key != pygame.K_TAB and len(self.text) < 50: self.text += event.unicode
        return None
    def draw(self, surf):
        if self.label: surf.blit(FONT_S.render(self.label, True, GREY_D), (self.rect.x, self.rect.y - 22))
        pygame.draw.rect(surf, WHITE, self.rect, border_radius=6)
        pygame.draw.rect(surf, PRIMARY if self.active else GREY, self.rect, 2, border_radius=6)
        surf.blit(FONT.render(self.text if self.text else self.placeholder, True, BLACK if self.text else GREY), (self.rect.x + 12, self.rect.y + 10))
    def get(self): return self.text
    def set(self, s): self.text = str(s)

M, IH = 40, 40
id_box, amt_box, cat_box, desc_box = InputBox(M, 105, 120, IH, 'ID', '001'), InputBox(M+145, 105, 140, IH, 'Amount', '0.00'), InputBox(M+310, 105, 180, IH, 'Category', 'Food'), InputBox(M+515, 105, 300, IH, 'Description', '...')
ins_btn, del_btn, upd_btn = Button((M, 175, 130, 44), 'Add', SUCCESS, (21, 120, 75)), Button((M+145, 175, 130, 44), 'Delete', DANGER, (187, 45, 59)), Button((M+290, 175, 130, 44), 'Update', WARNING, (230, 173, 0))
upd_amt_box = InputBox(M+435, 175, 140, 44, '', 'New amount')
filt_box = InputBox(M, 255, 220, IH, 'Filter by Category', '...')
filt_btn, all_btn, ref_btn = Button((M+240, 255, 110, IH), 'Filter'), Button((M+365, 255, 130, IH), 'Show All'), Button((M+510, 255, 110, IH), 'Refresh')

status_msg, status_type = '', 'info'
scroll_offset = 0
CW, LY = (W - M*2 - 40) // 3, 325
list_rect, chart_rect = pygame.Rect(M, LY, CW, H-LY-70), pygame.Rect(M+CW+20, LY, CW, (H-LY-70)//2-10)
pred_rect = pygame.Rect(M+2*(CW+20), LY, CW, H-LY-70)
anom_rect = pygame.Rect(M+CW+20, LY+chart_rect.height+20, CW, (H-LY-70)//2-10)

try:
    db = DB(DB_CONFIG)
    ok, rows = db.fetch_all()
    transactions, status_msg, status_type = (rows, f'Connected - {len(rows)} transactions', 'success') if ok else ([], 'Error: ' + str(rows), 'error')
except Exception as e:
    transactions, status_msg, status_type = [], 'DB error: ' + str(e), 'error'

predictions, anomalies = predict_monthly_expenses(transactions), detect_anomalies(transactions)

def draw_transactions(surf, rows, offset):
    pygame.draw.rect(surf, WHITE, list_rect, border_radius=10)
    pygame.draw.rect(surf, GREY_L, list_rect, 2, border_radius=10)
    surf.blit(FONT.render('Transaction History', True, BLACK), (list_rect.x+15, list_rect.y+12))
    for i, h in enumerate(['ID', 'Amount', 'Category', 'Date']):
        surf.blit(FONT_S.render(h, True, GREY_D), ([list_rect.x+15, list_rect.x+80, list_rect.x+180, list_rect.x+330][i], list_rect.y+52))
    surf.set_clip(pygame.Rect(list_rect.x+5, list_rect.y+75, list_rect.width-10, list_rect.height-80))
    y = list_rect.y + 80 + offset
    if not rows: surf.blit(FONT.render('No transactions', True, GREY_D), (list_rect.x + CW//2 - 70, y + 60))
    for i, r in enumerate(rows):
        if y > list_rect.y + list_rect.height: break
        if y + 40 >= list_rect.y + 75:
            if i % 2 == 0: pygame.draw.rect(surf, (250, 250, 251), pygame.Rect(list_rect.x+8, y-5, list_rect.width-16, 40), border_radius=6)
            for j, t in enumerate([str(r[0]), f'₹{r[1]:.2f}', str(r[2])[:18], str(r[3])]):
                surf.blit(FONT_S.render(t, True, BLACK), ([list_rect.x+15, list_rect.x+80, list_rect.x+180, list_rect.x+330][j], y))
        y += 40
    surf.set_clip(None)

def draw_pie_chart(surf, rows):
    pygame.draw.rect(surf, WHITE, chart_rect, border_radius=10)
    pygame.draw.rect(surf, GREY_L, chart_rect, 2, border_radius=10)
    surf.blit(FONT.render('Category Breakdown', True, BLACK), (chart_rect.x+15, chart_rect.y+15))
    if not rows: return surf.blit(FONT_S.render('No data', True, GREY_D), (chart_rect.x+CW//2-40, chart_rect.y+100))
    cat_tot = defaultdict(float)
    for r in rows: cat_tot[r[2]] += float(r[1])
    total = sum(cat_tot.values())
    if total == 0: return
    sorted_cats = sorted(cat_tot.items(), key=lambda x: x[1], reverse=True)[:8]
    cx, cy, rad, angle = chart_rect.x+CW//2, chart_rect.y+80, 50, -math.pi/2
    for i, (cat, amt) in enumerate(sorted_cats):
        pct, arc = amt/total, 2*math.pi*amt/total
        pts = [(cx, cy)] + [(cx+rad*math.cos(angle+arc*j/max(3, int(abs(arc)*50))), cy+rad*math.sin(angle+arc*j/max(3, int(abs(arc)*50)))) for j in range(max(3, int(abs(arc)*50))+1)]
        if len(pts) > 2: pygame.draw.polygon(surf, PIE_COLORS[i%len(PIE_COLORS)], pts); pygame.draw.polygon(surf, WHITE, pts, 2)
        angle += arc
    for i, (cat, amt) in enumerate(sorted_cats[:6]):
        y = chart_rect.y + 40 + i*30
        pygame.draw.rect(surf, PIE_COLORS[i%len(PIE_COLORS)], (chart_rect.x+15, y, 18, 18), border_radius=3)
        surf.blit(FONT_S.render(cat[:10], True, BLACK), (chart_rect.x+40, y-2))
        surf.blit(FONT_XS.render(f'₹{amt:.0f} ({amt/total*100:.0f}%)', True, GREY_D), (chart_rect.x+40, y+12))

def draw_predictions(surf, preds):
    pygame.draw.rect(surf, WHITE, pred_rect, border_radius=10)
    pygame.draw.rect(surf, GREY_L, pred_rect, 2, border_radius=10)
    surf.blit(FONT.render('Monthly Predictions (ML)', True, BLACK), (pred_rect.x+15, pred_rect.y+15))
    if not preds: return surf.blit(FONT_S.render('Need more data', True, GREY_D), (pred_rect.x+CW//2-70, pred_rect.y+100))
    y = pred_rect.y + 75
    for cat, d in sorted(preds.items(), key=lambda x: x[1]['predicted'], reverse=True)[:8]:
        if y + 70 > pred_rect.y + pred_rect.height - 20: break
        surf.blit(FONT.render(cat, True, BLACK), (pred_rect.x+20, y))
        surf.blit(FONT_ST.render(f"₹{d['predicted']:.2f}", True, SUCCESS), (pred_rect.x+20, y+22))
        surf.blit(FONT_S.render(f"{'↓' if d['trend']=='decreasing' else '↑'} {d['trend']}", True, SUCCESS if d['trend']=='decreasing' else WARNING), (pred_rect.x+20, y+48))
        surf.blit(FONT_XS.render(f"Confidence: {int(d['confidence']*100)}%", True, GREY_D), (pred_rect.x+160, y+50))
        y += 70

def draw_anomalies(surf, anom_list):
    pygame.draw.rect(surf, WHITE, anom_rect, border_radius=10)
    pygame.draw.rect(surf, GREY_L, anom_rect, 2, border_radius=10)
    surf.blit(FONT.render('Anomaly Detection', True, BLACK), (anom_rect.x+15, anom_rect.y+15))
    if not anom_list: return surf.blit(FONT_S.render('No anomalies', True, SUCCESS), (anom_rect.x+CW//2-60, anom_rect.y+100))
    y = anom_rect.y + 75
    for a in anom_list[:5]:
        if y + 65 > anom_rect.y + anom_rect.height - 20: break
        pygame.draw.circle(surf, DANGER, (anom_rect.x+30, y+10), 8)
        pygame.draw.circle(surf, WHITE, (anom_rect.x+30, y+10), 3)
        surf.blit(FONT_S.render(f"{a['category']} - ID: {a['transaction'][0]}", True, BLACK), (anom_rect.x+50, y))
        surf.blit(FONT_S.render(f"₹{a['amount']:.2f} (Expected: ₹{a['mean']:.2f})", True, DANGER), (anom_rect.x+50, y+20))
        surf.blit(FONT_XS.render(f"Deviation: {a['z_score']:.1f}σ", True, GREY_D), (anom_rect.x+50, y+40))
        y += 65

running = True
while running:
    mp = pygame.mouse.get_pos()
    for btn in [ins_btn, del_btn, upd_btn, filt_btn, all_btn, ref_btn]: btn.update_hover(mp)
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if ins_btn.is_clicked(event.pos):
                try:
                    ok, msg = db.insert_transaction(int(id_box.get()), float(amt_box.get()), cat_box.get() or 'uncategorized', date.today(), desc_box.get())
                    status_msg, status_type = msg, 'success' if ok else 'error'
                    if ok: ok, transactions = db.fetch_all(); predictions, anomalies = predict_monthly_expenses(transactions), detect_anomalies(transactions); id_box.set(''); amt_box.set(''); cat_box.set(''); desc_box.set('')
                except Exception as e: status_msg, status_type = 'Insert failed: ' + str(e), 'error'
            elif del_btn.is_clicked(event.pos):
                try:
                    ok, msg = db.delete_transaction(int(id_box.get()))
                    status_msg, status_type = msg, 'success' if ok else 'error'
                    if ok: ok, transactions = db.fetch_all(); predictions, anomalies = predict_monthly_expenses(transactions), detect_anomalies(transactions)
                except Exception as e: status_msg, status_type = 'Delete failed: ' + str(e), 'error'
            elif upd_btn.is_clicked(event.pos):
                try:
                    ok, msg = db.update_amount(int(id_box.get()), float(upd_amt_box.get()))
                    status_msg, status_type = msg, 'success' if ok else 'error'
                    if ok: ok, transactions = db.fetch_all(); predictions, anomalies = predict_monthly_expenses(transactions), detect_anomalies(transactions)
                except Exception as e: status_msg, status_type = 'Update failed: ' + str(e), 'error'
            elif ref_btn.is_clicked(event.pos):
                ok, rows = db.fetch_all()
                if ok: transactions, predictions, anomalies, status_msg, status_type = rows, predict_monthly_expenses(rows), detect_anomalies(rows), f'Refreshed - {len(rows)} transactions', 'success'
            elif filt_btn.is_clicked(event.pos):
                cat = filt_box.get()
                if not cat.strip(): status_msg, status_type = 'Enter category', 'error'
                else:
                    ok, rows = db.fetch_by_category(cat)
                    if ok: transactions, predictions, anomalies, status_msg, status_type = rows, predict_monthly_expenses(rows), detect_anomalies(rows), f'Filtered "{cat}" - {len(rows)} results', 'success'
            elif all_btn.is_clicked(event.pos):
                ok, rows = db.fetch_all()
                if ok: transactions, predictions, anomalies, status_msg, status_type = rows, predict_monthly_expenses(rows), detect_anomalies(rows), f'Showing all - {len(rows)}', 'success'
            for ib in [id_box, amt_box, cat_box, desc_box, upd_amt_box, filt_box]: ib.handle_event(event)
        elif event.type == pygame.MOUSEWHEEL:
            scroll_offset = max(min(scroll_offset + event.y * 30, 0), -max(0, len(transactions)*40-list_rect.height+80))
        for ib in [id_box, amt_box, cat_box, desc_box, upd_amt_box, filt_box]: ib.handle_event(event)
    
    SCREEN.fill(BG)
    SCREEN.blit(FONT_T.render('Expense Tracker', True, BLACK), (M, M))
    SCREEN.blit(FONT_S.render('AI-powered expense management', True, GREY_D), (M, M+35))
    SCREEN.blit(FONT_S.render(f'Total: ₹{sum(float(r[1]) for r in transactions):.2f} | Transactions: {len(transactions)} | Anomalies: {len(anomalies)}', True, PRIMARY), (M, M+58))
    
    for ib in [id_box, amt_box, cat_box, desc_box, upd_amt_box, filt_box]: ib.draw(SCREEN)
    for btn in [ins_btn, del_btn, upd_btn, filt_btn, all_btn, ref_btn]: btn.draw(SCREEN)
    
    pygame.draw.rect(SCREEN, SUCCESS if status_type == 'success' else (DANGER if status_type == 'error' else PRIMARY), pygame.Rect(0, H-50, W, 50))
    SCREEN.blit(FONT.render(status_msg, True, WHITE), (M, H-30))
    
    draw_transactions(SCREEN, transactions, scroll_offset)
    draw_pie_chart(SCREEN, transactions)
    draw_anomalies(SCREEN, anomalies)
    draw_predictions(SCREEN, predictions)
    
    pygame.display.flip()
    CLOCK.tick(60)

try: db.cursor.close(); db.conn.close()
except: pass
pygame.quit()
sys.exit()