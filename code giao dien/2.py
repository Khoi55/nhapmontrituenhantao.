# Bài 13 – Suy diễn tiến tính diện tích tam giác S khi biết α, β, c
# Tri thức đúng như hình: R1..R6. Có log từng bước suy diễn.
import math
from collections import OrderedDict

# -----------------------------
# HÀM TRỢ GIÚP
# -----------------------------
def deg2rad(x_deg: float) -> float:
    return x_deg * math.pi / 180.0

def pretty(name, val):
    # In gọn số nếu là float
    if isinstance(val, float):
        return f"{name} = {val:.6f}"
    return f"{name} = {val}"

# -----------------------------
# LUẬT SUY DIỄN (R1..R6)
# Mỗi luật có: tên, tập "cần" (requires), biến "suy" ra (yields), và công thức tính
# -----------------------------
class Rule:
    def __init__(self, name, requires, yields, func):
        self.name = name
        self.requires = tuple(requires)
        self.yields = yields
        self.func = func

    def fireable(self, known):
        return all(v in known for v in self.requires) and (self.yields not in known)

    def fire(self, known):
        return self.func(known)

rules = [
    # R1: gamma = pi - alpha - beta
    Rule("R1", ("alpha","beta"), "gamma",
         lambda K: math.pi - K["alpha"] - K["beta"]),

    # R2: p = a + b + c
    Rule("R2", ("a","b","c"), "p",
         lambda K: K["a"] + K["b"] + K["c"]),

    # R3: S = 1/2 * hc * c
    Rule("R3", ("hc","c"), "S",
         lambda K: 0.5 * K["hc"] * K["c"]),

    # R4: hc = b * sin(alpha)
    Rule("R4", ("b","alpha"), "hc",
         lambda K: K["b"] * math.sin(K["alpha"])),

    # R5: a = b * sin(alpha) / sin(beta)
    Rule("R5", ("b","alpha","beta"), "a",
         lambda K: K["b"] * math.sin(K["alpha"]) / math.sin(K["beta"])),

    # R6: b = c * sin(beta) / sin(gamma)
    Rule("R6", ("beta","gamma","c"), "b",
         lambda K: K["c"] * math.sin(K["beta"]) / math.sin(K["gamma"])),
]

# -----------------------------
# SUY DIỄN TIẾN
# -----------------------------
def forward_chaining(initial_known, goal="S", verbose=True):
    known = OrderedDict(initial_known)  # giữ thứ tự xuất hiện
    steps = []
    while goal not in known:
        fired_any = False
        for r in rules:
            if r.fireable(known):
                value = r.fire(known)
                known[r.yields] = value
                steps.append((r.name, r.requires, r.yields, value))
                if verbose:
                    req_txt = ", ".join(r.requires)
                    print(f"{r.name}: đủ {req_txt}  ⇒  sinh {pretty(r.yields, value)}")
                fired_any = True
                break
        if not fired_any:
            if verbose:
                print("Không còn luật nào kích hoạt được. Dừng.")
            break
    return known, steps

# -----------------------------
# VÍ DỤ CHẠY THỬ
# Nhập góc theo ĐỘ (có thể thay đổi); c theo đơn vị chiều dài tùy chọn.
# -----------------------------
alpha_deg = 30.0
beta_deg  = 50.0
c_value   = 12.0

initial = {
    "alpha": deg2rad(alpha_deg),  # đổi sang radian
    "beta" : deg2rad(beta_deg),
    "c"    : c_value,
}

print("=== DỮ LIỆU BAN ĐẦU ===")
print(pretty("alpha (deg)", alpha_deg))
print(pretty("beta  (deg)", beta_deg))
print(pretty("c", c_value))

# Kiểm tra tính hợp lệ góc
if alpha_deg <= 0 or beta_deg <= 0 or alpha_deg + beta_deg >= 180:
    raise ValueError("Góc không hợp lệ: cần 0<alpha,beta và alpha+beta<180°.")

print("\n=== SUY DIỄN TIẾN ===")
known, steps = forward_chaining(initial, goal="S", verbose=True)

print("\n=== KẾT QUẢ ===")
# In đầy đủ các đại lượng đã suy ra
for k, v in known.items():
    if k in ("alpha","beta","gamma"):
        # in cả độ cho dễ đọc
        deg = v * 180.0 / math.pi
        print(f"{k} = {deg:.6f} (deg)  [{v:.6f} rad]")
    else:
        print(pretty(k, v))

# Nếu muốn trình bày y hệt flow trong hình:
print("\n=== TÓM TẮT BƯỚC SUY DIỄN (đúng chuỗi R1→R6→R4→R3) ===")
for i, (name, reqs, y, val) in enumerate(steps, 1):
    print(f"Bước {i}: {name} dùng {', '.join(reqs)} ⇒ {y}")

# (Tùy chọn) tính thêm a và p nếu muốn:
if "a" in known and "b" in known and "c" in known:
    print(pretty("p", known.get("p", known["a"] + known["b"] + known["c"])))
