# -*- coding: utf-8 -*-
# Bài 12 – Dùng độ đo hỗn loạn (Entropy) để quyết định Mua/Không mua bằng ID3
# Tác giả: ChatGPT – viết theo đúng dữ liệu từ đề bài bạn gửi

from collections import Counter, defaultdict
import math
import pprint

# -----------------------------
# 1) DỮ LIỆU (đúng như bảng trong ảnh)
# -----------------------------
# Cột: Kích cỡ ∈ {Nhỏ, Trung bình, Lớn}
#      Màu sắc ∈ {Đỏ, Vàng, Xanh}
#      Hình dáng ∈ {Cầu, Hộp, Trụ, Nón}
#      Quyết định ∈ {Mua, Không mua}
data = [
    {"STT": 1, "Kích cỡ": "Trung bình", "Màu sắc": "Đỏ",  "Hình dáng": "Cầu", "Quyết định": "Mua"},
    {"STT": 2, "Kích cỡ": "Lớn",        "Màu sắc": "Vàng","Hình dáng": "Hộp", "Quyết định": "Mua"},
    {"STT": 3, "Kích cỡ": "Trung bình", "Màu sắc": "Xanh","Hình dáng": "Trụ", "Quyết định": "Không mua"},
    {"STT": 4, "Kích cỡ": "Nhỏ",        "Màu sắc": "Xanh","Hình dáng": "Cầu", "Quyết định": "Mua"},
    {"STT": 5, "Kích cỡ": "Trung bình", "Màu sắc": "Xanh","Hình dáng": "Nón", "Quyết định": "Không mua"},
    {"STT": 6, "Kích cỡ": "Nhỏ",        "Màu sắc": "Xanh","Hình dáng": "Nón", "Quyết định": "Không mua"},
    {"STT": 7, "Kích cỡ": "Trung bình", "Màu sắc": "Đỏ",  "Hình dáng": "Trụ", "Quyết định": "Mua"},
]

FEATURES = ["Kích cỡ", "Màu sắc", "Hình dáng"]
TARGET = "Quyết định"

# -----------------------------
# 2) HÀM TOÁN HỌC: Entropy, Gain
# -----------------------------
def entropy(rows):
    """Entropy của nhãn (Quyết định) trên tập con rows."""
    counts = Counter(r[TARGET] for r in rows)
    n = len(rows)
    if n == 0:
        return 0.0
    H = 0.0
    for c in counts.values():
        p = c / n
        if p > 0:
            H -= p * math.log2(p)
    return H

def split_by_feature(rows, feature):
    """Chia tập theo từng giá trị của feature -> dict: value -> list of rows."""
    groups = defaultdict(list)
    for r in rows:
        groups[r[feature]].append(r)
    return groups

def entropy_after_split(rows, feature):
    """Entropy trung bình có trọng số sau khi chia theo feature."""
    n = len(rows)
    groups = split_by_feature(rows, feature)
    H = 0.0
    for v, subset in groups.items():
        H += (len(subset) / n) * entropy(subset)
    return H, groups

def information_gain(rows, feature):
    """Gain = H(before) - H(after)."""
    H_before = entropy(rows)
    H_after, groups = entropy_after_split(rows, feature)
    return H_before - H_after, H_before, H_after, groups

# -----------------------------
# 3) TÍNH TOÁN TỪNG BƯỚC (giống phần trình bày trong ảnh)
# -----------------------------
print("\n===== BƯỚC 1: Entropy ban đầu của toàn bộ tập =====")
H_all = entropy(data)
print(f"H(Quyết định) = {H_all:.4f}")

print("\n===== BƯỚC 2: Entropy sau khi chia & Information Gain cho từng thuộc tính =====")
calc_table = {}
for f in FEATURES:
    gain, H_before, H_after, groups = information_gain(data, f)
    print(f"\n--- Thuộc tính: {f} ---")
    print(f"Entropy sau khi chia (weighted) = {H_after:.4f}")
    print(f"Information Gain = {gain:.4f}")
    # ghi chi tiết từng nhóm
    for v, subset in groups.items():
        print(f"  • {f} = {v:<11} -> {len(subset)} mẫu,"
              f" Entropy = {entropy(subset):.4f}, Nhãn: {Counter(r[TARGET] for r in subset)}")
    calc_table[f] = {"gain": gain, "H_after": H_after, "groups": groups}

# -----------------------------
# 4) XÂY CÂY QUYẾT ĐỊNH (ID3)
# -----------------------------
class Leaf:
    def __init__(self, rows):
        self.counts = Counter(r[TARGET] for r in rows)
        self.prediction = self.counts.most_common(1)[0][0]
    def __repr__(self):
        return f"Leaf(pred={self.prediction}, counts={dict(self.counts)})"

class DecisionNode:
    def __init__(self, feature, branches):
        self.feature = feature           # tên thuộc tính để chia
        self.branches = branches         # dict: value -> (subtree)
    def __repr__(self):
        return f"Node({self.feature}, branches={list(self.branches.keys())})"

def id3(rows, features):
    # Nếu tất cả cùng 1 nhãn -> lá
    lbls = [r[TARGET] for r in rows]
    if len(set(lbls)) == 1:
        return Leaf(rows)
    # Nếu hết feature -> lá theo đa số
    if not features:
        return Leaf(rows)
    # Chọn feature có Gain lớn nhất
    best_f, best_gain = None, -1
    best_groups = None
    for f in features:
        gain, _, _, groups = information_gain(rows, f)
        if gain > best_gain:
            best_gain, best_f, best_groups = gain, f, groups
    # Nếu gain = 0 -> lá theo đa số
    if best_gain <= 1e-12:
        return Leaf(rows)
    # Đệ quy
    remaining = [f for f in features if f != best_f]
    branches = {}
    for v, subset in best_groups.items():
        branches[v] = id3(subset, remaining)
    return DecisionNode(best_f, branches)

tree = id3(data, FEATURES)

# -----------------------------
# 5) IN CÂY THEO DẠNG DỄ ĐỌC
# -----------------------------
def print_tree(node, indent=""):
    if isinstance(node, Leaf):
        print(indent + f"→ Dự đoán: {node.prediction}  {dict(node.counts)}")
        return
    print(indent + f"[Chia theo: {node.feature}]")
    for value, sub in node.branches.items():
        print(indent + f" ├─ {node.feature} = {value}")
        print_tree(sub, indent + " │   ")
print("\n===== CÂY QUYẾT ĐỊNH (ID3) =====")
print_tree(tree)

# -----------------------------
# 6) HÀM DỰ ĐOÁN
# -----------------------------
def predict_one(node, x):
    if isinstance(node, Leaf):
        return node.prediction
    v = x.get(node.feature)
    if v in node.branches:
        return predict_one(node.branches[v], x)
    # nếu gặp giá trị lạ -> đa số toàn cục ở node hiện tại
    # gom tất cả lá con để tìm đa số
    def collect_counts(n):
        if isinstance(n, Leaf):
            return Counter(n.counts)
        out = Counter()
        for s in n.branches.values():
            out += collect_counts(s)
        return out
    majority = collect_counts(node).most_common(1)[0][0]
    return majority

# Ví dụ thử dự đoán:
samples = [
    {"Kích cỡ":"Trung bình","Màu sắc":"Đỏ","Hình dáng":"Trụ"},
    {"Kích cỡ":"Nhỏ","Màu sắc":"Xanh","Hình dáng":"Nón"},
    {"Kích cỡ":"Lớn","Màu sắc":"Vàng","Hình dáng":"Hộp"},
    {"Kích cỡ":"Trung bình","Màu sắc":"Xanh","Hình dáng":"Trụ"},
]
print("\n===== THỬ DỰ ĐOÁN =====")
for i, x in enumerate(samples, 1):
    print(f"Mẫu {i}: {x} -> {predict_one(tree, x)}")

# -----------------------------
# 7) (TÙY CHỌN) In ra các giá trị tính toán gọn gàng
# -----------------------------
print("\n===== TÓM TẮT GAIN =====")
for f, d in sorted(calc_table.items(), key=lambda kv: -kv[1]["gain"]):
    print(f"{f:10s} | Gain = {d['gain']:.4f} | H_after = {d['H_after']:.4f}")
