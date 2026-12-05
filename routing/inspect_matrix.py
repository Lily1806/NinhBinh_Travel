"""In nhanh một số chặng tiêu biểu từ bảng `travel_matrix` để kiểm chứng độ hợp lý."""

from __future__ import annotations

from etl.db import get_conn

SAMPLE_PAIRS = [
    ("hub_ha_noi", "trang-an"),
    ("hub_ga_ninh_binh", "tam-coc"),
    ("trang-an", "co-do-hoa-lu"),
    ("trang-an", "hang-mua"),
    ("trang-an", "chua-bai-dinh"),
    ("tam-coc", "chua-bich-dong"),
    ("tam-coc", "thung-nham"),
    ("tam-coc", "nha-tho-da-phat-diem"),
    ("tam-coc", "vuon-quoc-gia-cuc-phuong"),
    ("chua-bai-dinh", "dam-van-long"),
    ("pho-co-hoa-lu", "nui-non-nuoc"),
]


def main() -> None:
    with get_conn() as conn, conn.cursor() as cur:
        total = cur.execute("SELECT mode, count(*) FROM travel_matrix GROUP BY mode ORDER BY mode").fetchall()
        print("Tổng số dòng travel_matrix:", total)
        print()
        print(f"{'Từ':24s} -> {'Đến':26s} | {'Ô tô':16s} | {'Xe máy':16s}")
        print("-" * 92)
        for a, b in SAMPLE_PAIRS:
            car = cur.execute(
                "SELECT distance_km, duration_min FROM travel_matrix WHERE from_id=%s AND to_id=%s AND mode='car'",
                (a, b),
            ).fetchone()
            moto = cur.execute(
                "SELECT distance_km, duration_min FROM travel_matrix WHERE from_id=%s AND to_id=%s AND mode='motorbike'",
                (a, b),
            ).fetchone()
            c_s = f"{car[0]:5.1f} km / {car[1]:5.1f}p" if car else "—"
            m_s = f"{moto[0]:5.1f} km / {moto[1]:5.1f}p" if moto else "—"
            print(f"{a:24s} -> {b:26s} | {c_s:16s} | {m_s:16s}")


if __name__ == "__main__":
    main()
