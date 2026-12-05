"""Sinh và xác thực bộ dữ liệu đánh giá cho Mốc M1:
1. 40 hồ sơ persona đa dạng (`eval/personas/personas.yaml`)
2. 15 lịch trình tham chiếu chuẩn (`eval/reference/reference_itineraries.yaml`)
3. 100 câu tiếng Việt tự nhiên có nhãn `TripRequest` (`eval/parse_testset/utterances.yaml`)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from engine.models import TripRequest
from etl.db import get_conn

ROOT = Path(__file__).resolve().parent.parent
OUT_PERSONAS = ROOT / "eval" / "personas" / "personas.yaml"
OUT_REFS = ROOT / "eval" / "reference" / "reference_itineraries.yaml"
OUT_PARSE = ROOT / "eval" / "parse_testset" / "utterances.yaml"


PERSONAS: list[dict[str, Any]] = [
    # --- 1. CẶP ĐÔI (6) ---
    {
        "id": "P01", "title": "Cặp đôi 2N1Đ ngân sách 3 triệu, xe máy, thích chụp ảnh & thiên nhiên",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an", "hang-mua"], "wish_visit": ["pho-co-hoa-lu"], "start_date": "2027-05-29", "transport_mode": "motorbike", "group_type": "cap_doi", "interests": ["thien_nhien", "chup_anh", "am_thuc"], "activity_level": 4, "lodging_pref": "homestay"},
    },
    {
        "id": "P02", "title": "Cặp đôi 1 ngày đi từ Hà Nội bằng limousine, thích Tam Cốc mùa lúa chín",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 2200000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["tam-coc", "hang-mua"], "start_date": "2027-05-30", "transport_mode": "bus_train", "group_type": "cap_doi", "interests": ["chup_anh", "thien_nhien"], "activity_level": 4},
    },
    {
        "id": "P03", "title": "Cặp đôi nghỉ dưỡng 2N1Đ ngân sách 7 triệu, resort & suối khoáng Kênh Gà",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 7000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["minawa-kenh-ga", "dam-van-long"], "start_date": "2027-01-16", "transport_mode": "car", "group_type": "cap_doi", "interests": ["nghi_duong", "thien_nhien"], "activity_level": 2, "pace": "thong_tha", "lodging_pref": "resort"},
    },
    {
        "id": "P04", "title": "Cặp đôi 3N2Đ ô tô cá nhân, khám phá rộng gồm cả Phát Diệm & Cúc Phương",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 6500000, "budget_scope": "total", "num_days": 3, "num_people": 2, "must_visit": ["trang-an", "vuon-quoc-gia-cuc-phuong", "nha-tho-da-phat-diem"], "start_date": "2027-04-24", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien", "lich_su", "chup_anh"], "activity_level": 4},
    },
    {
        "id": "P05", "title": "Cặp đôi ăn chay 2N1Đ, thích tâm linh & yên tĩnh",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3500000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["chua-bai-dinh", "chua-bich-dong"], "start_date": "2027-03-13", "transport_mode": "motorbike", "group_type": "cap_doi", "interests": ["tam_linh", "van_hoa"], "vegetarian": True, "activity_level": 3},
    },
    {
        "id": "P06", "title": "Cặp đôi đi dịp mùa mưa tháng 8, cần phương án phù hợp thời tiết",
        "category": "cap_doi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3200000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an"], "start_date": "2027-08-14", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien", "van_hoa"], "activity_level": 3},
    },

    # --- 2. GIA ĐÌNH CÓ TRẺ NHỎ (6) ---
    {
        "id": "P07", "title": "Gia đình 4 người (2 bé) đi 1 ngày ô tô cá nhân, vận động nhẹ",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3200000, "budget_scope": "total", "num_days": 1, "num_people": 4, "num_children": 2, "must_visit": ["trang-an"], "wish_visit": ["co-do-hoa-lu"], "start_date": "2027-03-20", "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "lich_su"], "activity_level": 2, "pace": "thong_tha"},
    },
    {
        "id": "P08", "title": "Gia đình 4 người (2 bé) 2N1Đ, thích động vật: Thung Nham + Bảo tồn Gấu",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 6000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "num_children": 2, "must_visit": ["thung-nham", "co-so-bao-ton-gau-ninh-binh"], "start_date": "2027-04-10", "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "van_hoa"], "activity_level": 2, "day_start": "08:00", "day_end": "20:00"},
    },
    {
        "id": "P09", "title": "Gia đình 5 người (2 bé, 1 ông bà) 2N1Đ thuê xe 7 chỗ có tài xế",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 10000000, "budget_scope": "total", "num_days": 2, "num_people": 5, "num_children": 2, "num_seniors": 1, "must_visit": ["trang-an", "chua-bai-dinh", "pho-co-hoa-lu"], "start_date": "2027-03-27", "transport_mode": "rental_car_driver", "group_type": "gia_dinh_tre_nho", "interests": ["tam_linh", "thien_nhien", "giai_tri_dem"], "activity_level": 2},
    },
    {
        "id": "P10", "title": "Gia đình 4 người (1 bé) 3N2Đ mùa bướm Cúc Phương + Hồ Đồng Chương",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 8500000, "budget_scope": "total", "num_days": 3, "num_people": 4, "num_children": 1, "must_visit": ["vuon-quoc-gia-cuc-phuong", "ho-dong-chuong", "tam-coc"], "start_date": "2027-04-23", "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "nghi_duong"], "activity_level": 2},
    },
    {
        "id": "P11", "title": "Gia đình 3 người (1 bé) đi tàu hỏa 2N1Đ, không tự lái",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 4500000, "budget_scope": "total", "num_days": 2, "num_people": 3, "num_children": 1, "must_visit": ["tam-coc", "pho-co-hoa-lu"], "start_date": "2027-06-05", "transport_mode": "bus_train", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "am_thuc"], "activity_level": 2},
    },
    {
        "id": "P12", "title": "Gia đình có trẻ nhỏ tránh điểm leo núi, thích trải nghiệm nông trại",
        "category": "gia_dinh_tre_nho", "expect_feasible": True,
        "trip_request": {"budget_vnd": 5000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "num_children": 2, "must_visit": ["hang-trau-buffalo-cave"], "avoid": ["hang-mua"], "start_date": "2027-10-16", "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "van_hoa"], "activity_level": 2},
    },

    # --- 3. NGƯỜI LỚN TUỔI & TÂM LINH (5) ---
    {
        "id": "P13", "title": "Nhóm 4 người lớn tuổi 2N1Đ thuê xe có tài xế, hành hương tâm linh",
        "category": "nguoi_lon_tuoi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 8000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "num_seniors": 4, "must_visit": ["chua-bai-dinh", "co-do-hoa-lu", "nha-tho-da-phat-diem"], "start_date": "2027-03-06", "transport_mode": "rental_car_driver", "group_type": "nguoi_lon_tuoi", "interests": ["tam_linh", "lich_su"], "activity_level": 2, "pace": "thong_tha", "day_start": "08:00", "day_end": "20:00"},
    },
    {
        "id": "P14", "title": "2 ông bà đi 1 ngày thăm Tràng An + Cố đô Hoa Lư, ăn chay",
        "category": "nguoi_lon_tuoi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3500000, "budget_scope": "total", "num_days": 1, "num_people": 2, "num_seniors": 2, "must_visit": ["trang-an", "co-do-hoa-lu"], "start_date": "2027-03-10", "transport_mode": "rental_car_driver", "group_type": "nguoi_lon_tuoi", "interests": ["tam_linh", "lich_su"], "vegetarian": True, "activity_level": 2},
    },
    {
        "id": "P15", "title": "Nhóm 4 bác lớn tuổi muốn đi Hang Múa (cần chọn option chân núi hoặc cảnh báo)",
        "category": "nguoi_lon_tuoi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 7500000, "budget_scope": "total", "num_days": 2, "num_people": 4, "num_seniors": 4, "must_visit": ["hang-mua", "tam-coc"], "start_date": "2027-10-20", "transport_mode": "rental_car_driver", "group_type": "nguoi_lon_tuoi", "interests": ["thien_nhien", "chup_anh"], "activity_level": 2},
    },
    {
        "id": "P16", "title": "2 người cao tuổi nghỉ dưỡng 2N1Đ tại Kênh Gà + Đầm Vân Long",
        "category": "nguoi_lon_tuoi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 7000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "num_seniors": 2, "must_visit": ["minawa-kenh-ga", "dam-van-long"], "start_date": "2027-11-12", "transport_mode": "car", "group_type": "nguoi_lon_tuoi", "interests": ["nghi_duong", "thien_nhien"], "activity_level": 1, "pace": "thong_tha"},
    },
    {
        "id": "P17", "title": "Đoàn 6 cô chú hành hương đầu xuân sau Tết (12/02/2027 – lễ hội Bái Đính)",
        "category": "nguoi_lon_tuoi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 11000000, "budget_scope": "total", "num_days": 2, "num_people": 6, "num_seniors": 6, "must_visit": ["chua-bai-dinh", "den-thai-vi", "chua-nhat-tru"], "start_date": "2027-02-12", "transport_mode": "rental_car_driver", "group_type": "nguoi_lon_tuoi", "interests": ["tam_linh", "lich_su"], "activity_level": 2},
    },

    # --- 4. NHÓM BẠN TRẺ (6) ---
    {
        "id": "P18", "title": "Nhóm 6 bạn 3N2Đ thích ăn uống, chụp ảnh, lịch trình dày",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 2500000, "budget_scope": "per_person", "num_days": 3, "num_people": 6, "must_visit": ["trang-an", "hang-mua", "pho-co-hoa-lu"], "wish_visit": ["tuyet-tinh-coc-am-tien", "thung-nham"], "start_date": "2027-05-22", "transport_mode": "rental_car_driver", "group_type": "nhom_ban", "interests": ["am_thuc", "chup_anh", "giai_tri_dem", "thien_nhien"], "activity_level": 5, "pace": "day"},
    },
    {
        "id": "P19", "title": "Nhóm 4 sinh viên phượt xe máy 2N1Đ ngân sách tiết kiệm 1.2tr/người",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 1200000, "budget_scope": "per_person", "num_days": 2, "num_people": 4, "must_visit": ["hang-mua"], "start_date": "2027-10-09", "transport_mode": "motorbike", "group_type": "nhom_ban", "interests": ["chup_anh", "phieu_luu", "am_thuc"], "activity_level": 5, "lodging_pref": "homestay"},
    },
    {
        "id": "P20", "title": "Nhóm 5 bạn (khách lẻ đò/xe máy!) 2N1Đ thích trekking Cúc Phương",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 10000000, "budget_scope": "total", "num_days": 2, "num_people": 5, "must_visit": ["vuon-quoc-gia-cuc-phuong", "dam-van-long"], "start_date": "2027-04-17", "transport_mode": "motorbike", "group_type": "nhom_ban", "interests": ["phieu_luu", "thien_nhien"], "activity_level": 5},
    },
    {
        "id": "P21", "title": "Nhóm 3 bạn đi 1 ngày từ Hà Nội bằng xe máy, không chỉ định điểm trước",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 2500000, "budget_scope": "total", "num_days": 1, "num_people": 3, "must_visit": [], "start_date": "2027-03-14", "transport_mode": "motorbike", "group_type": "nhom_ban", "interests": ["thien_nhien", "chup_anh"], "activity_level": 4},
    },
    {
        "id": "P22", "title": "Nhóm 4 bạn đi dịp 30/4 (cao điểm), tránh chỗ quá đông",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 9000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "must_visit": ["dam-van-long", "dong-thien-ha"], "avoid": ["trang-an", "chua-bai-dinh"], "start_date": "2027-04-30", "transport_mode": "car", "group_type": "nhom_ban", "interests": ["thien_nhien", "chup_anh"], "activity_level": 4},
    },
    {
        "id": "P23", "title": "Nhóm 4 bạn 2N1Đ thích điểm mới Đàn Kính Thiên Thung Ui + Phố cổ Hoa Lư",
        "category": "nhom_ban", "expect_feasible": True,
        "trip_request": {"budget_vnd": 7500000, "budget_scope": "total", "num_days": 2, "num_people": 4, "must_visit": ["dan-kinh-thien-trang-an", "pho-co-hoa-lu"], "start_date": "2027-11-06", "transport_mode": "car", "group_type": "nhom_ban", "interests": ["chup_anh", "van_hoa", "giai_tri_dem"], "activity_level": 3},
    },

    # --- 5. ĐI MỘT MÌNH & KHÁCH NƯỚC NGOÀI (5) ---
    {
        "id": "P24", "title": "Khách đi một mình 2N1Đ bằng tàu hỏa + thuê xe máy, ngân sách 2 triệu",
        "category": "mot_minh", "expect_feasible": True,
        "trip_request": {"budget_vnd": 2000000, "budget_scope": "total", "num_days": 2, "num_people": 1, "must_visit": ["trang-an", "chua-bich-dong"], "start_date": "2027-10-12", "transport_mode": "bus_train", "group_type": "mot_minh", "interests": ["thien_nhien", "lich_su", "chup_anh"], "activity_level": 4},
    },
    {
        "id": "P25", "title": "Solo backpacker 3N2Đ thích lịch sử, làng nghề & bảo tàng (ngày thường)",
        "category": "mot_minh", "expect_feasible": True,
        "trip_request": {"budget_vnd": 2800000, "budget_scope": "total", "num_days": 3, "num_people": 1, "must_visit": ["co-do-hoa-lu", "bao-tang-ninh-binh", "lang-theu-van-lam", "nha-tho-da-phat-diem"], "start_date": "2027-03-17", "transport_mode": "motorbike", "group_type": "mot_minh", "interests": ["lich_su", "lang_nghe", "van_hoa"], "activity_level": 3},
    },
    {
        "id": "P26", "title": "Khách nước ngoài 2 người 2N1Đ, thích đạp xe Tam Cốc, Bảo tồn Gấu & phố Tây",
        "category": "khach_nuoc_ngoai", "expect_feasible": True,
        "trip_request": {"budget_vnd": 5500000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["tam-coc", "co-so-bao-ton-gau-ninh-binh", "pho-tay-tam-coc"], "start_date": "2027-11-18", "transport_mode": "bus_train", "group_type": "cap_doi", "interests": ["thien_nhien", "van_hoa", "giai_tri_dem"], "activity_level": 4, "language": "en"},
    },
    {
        "id": "P27", "title": "Solo đi trong ngày từ Ninh Bình (không tính chi phí từ Hà Nội)",
        "category": "mot_minh", "expect_feasible": True,
        "trip_request": {"budget_vnd": 700000, "budget_scope": "total", "num_days": 1, "num_people": 1, "must_visit": ["trang-an"], "origin": "ninh_binh", "budget_includes_intercity": False, "start_date": "2027-03-22", "transport_mode": "motorbike", "group_type": "mot_minh", "interests": ["thien_nhien"], "activity_level": 3},
    },
    {
        "id": "P28", "title": "Khách nước ngoài 2 người 3N2Đ yêu thích nhiếp ảnh & động vật hoang dã",
        "category": "khach_nuoc_ngoai", "expect_feasible": True,
        "trip_request": {"budget_vnd": 8000000, "budget_scope": "total", "num_days": 3, "num_people": 2, "must_visit": ["dam-van-long", "thung-nham", "vuon-quoc-gia-cuc-phuong"], "start_date": "2027-11-25", "transport_mode": "rental_car_driver", "group_type": "cap_doi", "interests": ["thien_nhien", "chup_anh"], "activity_level": 4, "language": "en"},
    },

    # --- 6. ĐIỂM ĐẶC THÙ / KHÔNG CHỌN ĐIỂM / DỊ ỨNG / NGÀY ĐẶC BIỆT (6) ---
    {
        "id": "P29", "title": "Không chỉ định địa điểm nào — 2 ngày, 2 người, ngân sách 4 triệu",
        "category": "no_poi_input", "expect_feasible": True,
        "trip_request": {"budget_vnd": 4000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": [], "start_date": "2027-04-03", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien", "am_thuc"], "activity_level": 3},
    },
    {
        "id": "P30", "title": "Chỉ chọn 1 điểm (Nhà thờ đá Phát Diệm) — 2 ngày, 2 người",
        "category": "single_poi", "expect_feasible": True,
        "trip_request": {"budget_vnd": 3800000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["nha-tho-da-phat-diem"], "start_date": "2027-12-18", "transport_mode": "car", "group_type": "cap_doi", "interests": ["lich_su", "van_hoa", "lang_nghe"], "activity_level": 2},
    },
    {
        "id": "P31", "title": "Đi dịp Giáng sinh 24/12 muốn thăm Nhà thờ đá Phát Diệm",
        "category": "seasonal_event", "expect_feasible": True,
        "trip_request": {"budget_vnd": 4500000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["nha-tho-da-phat-diem", "pho-co-hoa-lu"], "start_date": "2026-12-24", "transport_mode": "car", "group_type": "cap_doi", "interests": ["van_hoa", "giai_tri_dem"], "activity_level": 3},
    },
    {
        "id": "P32", "title": "Khách dị ứng hải sản, 2N1Đ, 4 người, tập trung đặc sản dê núi & cơm cháy",
        "category": "dietary", "expect_feasible": True,
        "trip_request": {"budget_vnd": 7000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "must_visit": ["trang-an", "co-do-hoa-lu"], "start_date": "2027-03-21", "transport_mode": "car", "group_type": "nhom_ban", "interests": ["am_thuc", "thien_nhien"], "allergies": ["hai_san"], "activity_level": 3},
    },
    {
        "id": "P33", "title": "Chuyến đi 4 ngày 3 đêm đầy đủ nhất cho gia đình 4 người",
        "category": "long_trip", "expect_feasible": True,
        "trip_request": {"budget_vnd": 14000000, "budget_scope": "total", "num_days": 4, "num_people": 4, "num_children": 1, "must_visit": ["trang-an", "tam-coc", "chua-bai-dinh", "vuon-quoc-gia-cuc-phuong", "nha-tho-da-phat-diem"], "start_date": "2027-04-15", "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "interests": ["thien_nhien", "tam_linh", "lich_su"], "activity_level": 3},
    },
    {
        "id": "P34", "title": "Đi đúng Mùng 3 Tết 2027 (08/02/2027) — cần cảnh báo đông & giá tăng",
        "category": "holiday_tet", "expect_feasible": True,
        "trip_request": {"budget_vnd": 5000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["chua-bai-dinh", "trang-an"], "start_date": "2027-02-08", "transport_mode": "car", "group_type": "cap_doi", "interests": ["tam_linh", "thien_nhien"], "activity_level": 3},
    },

    # --- 7. EDGE CASES / KHÔNG KHẢ THI / MÂU THUẪN (6) ---
    {
        "id": "P35", "title": "[Infeasible] Ngân sách quá thấp: 2 người 1 ngày tổng 250k bắt buộc đi Tràng An (vé đã 600k)",
        "category": "infeasible_budget", "expect_feasible": False,
        "trip_request": {"budget_vnd": 250000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["trang-an"], "start_date": "2027-03-20", "transport_mode": "motorbike", "group_type": "cap_doi", "interests": ["thien_nhien"], "activity_level": 3},
    },
    {
        "id": "P36", "title": "[Infeasible] Ngân sách quá thấp cho 2N1Đ 4 người (tổng 600k gồm cả ở và ăn)",
        "category": "infeasible_budget", "expect_feasible": False,
        "trip_request": {"budget_vnd": 600000, "budget_scope": "total", "num_days": 2, "num_people": 4, "must_visit": ["tam-coc", "hang-mua"], "start_date": "2027-04-10", "transport_mode": "car", "group_type": "nhom_ban", "interests": ["thien_nhien"], "activity_level": 4},
    },
    {
        "id": "P37", "title": "[Infeasible] Đóng cửa theo thứ: đi 1 ngày Thứ Ba bắt buộc thăm Cơ sở Bảo tồn Gấu (nghỉ Thứ Ba)",
        "category": "closed_weekday", "expect_feasible": False,
        "trip_request": {"budget_vnd": 3000000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["co-so-bao-ton-gau-ninh-binh"], "start_date": "2027-03-16", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien"], "activity_level": 2},
    },
    {
        "id": "P38", "title": "[Infeasible] Đóng cửa cuối tuần: đi 1 ngày Thứ Bảy bắt buộc thăm Bảo tàng tỉnh Ninh Bình (chỉ mở T2–T6)",
        "category": "closed_weekday", "expect_feasible": False,
        "trip_request": {"budget_vnd": 2500000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["bao-tang-ninh-binh"], "start_date": "2027-03-20", "transport_mode": "car", "group_type": "cap_doi", "interests": ["lich_su"], "activity_level": 2},
    },
    {
        "id": "P39", "title": "[Infeasible] Yêu cầu mâu thuẫn: must_visit trùng với avoid",
        "category": "contradictory", "expect_feasible": False,
        "trip_request": {"budget_vnd": 4000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an"], "avoid": ["trang-an"], "start_date": "2027-03-20", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien"], "activity_level": 3},
    },
    {
        "id": "P40", "title": "[Infeasible] Nhồi quá nhiều điểm dài vào 1 ngày (Tràng An + Cúc Phương + Thung Nham + Bái Đính + Phát Diệm)",
        "category": "overpacked_day", "expect_feasible": False,
        "trip_request": {"budget_vnd": 5000000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["trang-an", "vuon-quoc-gia-cuc-phuong", "thung-nham", "chua-bai-dinh", "nha-tho-da-phat-diem"], "start_date": "2027-03-21", "transport_mode": "car", "group_type": "cap_doi", "interests": ["thien_nhien"], "activity_level": 4},
    },
]


REFERENCE_ITINERARIES: list[dict[str, Any]] = [
    {"id": "R01", "days": 1, "profile": "Cặp đôi / kinh điển 1 ngày", "persona_ref": "P02", "days_pois": [["tam-coc", "chua-bich-dong", "hang-mua"]], "lodging_zone": None, "source": "Tổng hợp tuyến Tam Cốc – Hang Múa phổ biến (visitninhbinh.com.vn)"},
    {"id": "R02", "days": 1, "profile": "Gia đình có trẻ nhỏ 1 ngày nhẹ nhàng", "persona_ref": "P07", "days_pois": [["co-do-hoa-lu", "trang-an"]], "lodging_zone": None, "source": "Tổng hợp tuyến di sản lõi Hoa Lư – Tràng An"},
    {"id": "R03", "days": 1, "profile": "Tâm linh người lớn tuổi 1 ngày", "persona_ref": "P14", "days_pois": [["co-do-hoa-lu", "chua-nhat-tru", "trang-an"]], "lodging_zone": None, "source": "Tuyến hành hương nhẹ, địa hình phẳng"},
    {"id": "R04", "days": 1, "profile": "Thiên nhiên ít đông (Gia Viễn)", "persona_ref": None, "days_pois": [["chua-dich-long", "dam-van-long", "minawa-kenh-ga"]], "lodging_zone": None, "source": "Tuyến Gia Viễn yên tĩnh"},
    {"id": "R05", "days": 1, "profile": "Khám phá sinh thái Cúc Phương trọn ngày", "persona_ref": None, "days_pois": [["co-so-bao-ton-gau-ninh-binh", "vuon-quoc-gia-cuc-phuong"]], "lodging_zone": None, "source": "Tuyến Nho Quan – Cúc Phương"},
    {"id": "R06", "days": 2, "profile": "Cặp đôi 2N1Đ kinh điển + chụp ảnh", "persona_ref": "P01", "days_pois": [["co-do-hoa-lu", "trang-an", "pho-co-hoa-lu"], ["tam-coc", "chua-bich-dong", "hang-mua"]], "lodging_zone": "tam_coc_bich_dong", "source": "Lịch trình 2N1Đ chuẩn từ Cổng du lịch Ninh Bình"},
    {"id": "R07", "days": 2, "profile": "Gia đình có trẻ nhỏ 2N1Đ (động vật & sinh thái)", "persona_ref": "P08", "days_pois": [["co-so-bao-ton-gau-ninh-binh", "thung-nham"], ["co-do-hoa-lu", "trang-an"]], "lodging_zone": "tam_coc_bich_dong", "source": "Tuyến gia đình ưu tiên trải nghiệm động vật & ít leo bậc"},
    {"id": "R08", "days": 2, "profile": "Nghỉ dưỡng suối khoáng Kênh Gà 2N1Đ", "persona_ref": "P03", "days_pois": [["dam-van-long", "minawa-kenh-ga"], ["chua-bai-dinh", "pho-co-hoa-lu"]], "lodging_zone": "bai_dinh_gia_vien", "source": "Tuyến nghỉ dưỡng Gia Viễn"},
    {"id": "R09", "days": 2, "profile": "Hành hương tâm linh cho người lớn tuổi 2N1Đ", "persona_ref": "P13", "days_pois": [["chua-bai-dinh", "co-do-hoa-lu"], ["nha-tho-da-phat-diem", "den-nguyen-cong-tru"]], "lodging_zone": "tp_ninh_binh", "source": "Tuyến tâm linh – kiến trúc di tích"},
    {"id": "R10", "days": 2, "profile": "Tránh đông dịp lễ 30/4 (Vân Long – Thiên Hà)", "persona_ref": "P22", "days_pois": [["dam-van-long", "chua-dich-long"], ["dong-thien-ha", "chua-ban-long", "den-thai-vi"]], "lodging_zone": "trang_an_hoa_lu", "source": "Tuyến thay thế tránh đông cao điểm lễ"},
    {"id": "R11", "days": 2, "profile": "Solo tiết kiệm đi tàu hỏa 2N1Đ", "persona_ref": "P24", "days_pois": [["trang-an", "tuyet-tinh-coc-am-tien", "pho-co-hoa-lu"], ["chua-bich-dong", "den-thai-vi", "nui-non-nuoc"]], "lodging_zone": "tp_ninh_binh", "source": "Tuyến gọn gần ga Ninh Bình"},
    {"id": "R12", "days": 2, "profile": "Khách quốc tế 2N1Đ (đạp xe & bảo tồn)", "persona_ref": "P26", "days_pois": [["tam-coc", "dong-am-tien-ho-sen-tam-coc", "pho-tay-tam-coc"], ["co-so-bao-ton-gau-ninh-binh", "chua-bich-dong"]], "lodging_zone": "tam_coc_bich_dong", "source": "Tuyến phổ biến khách quốc tế ở Tam Cốc"},
    {"id": "R13", "days": 3, "profile": "Khám phá trọn vẹn Ninh Bình 3N2Đ", "persona_ref": "P04", "days_pois": [["co-do-hoa-lu", "trang-an", "pho-co-hoa-lu"], ["vuon-quoc-gia-cuc-phuong", "co-so-bao-ton-gau-ninh-binh"], ["nha-tho-da-phat-diem", "lang-chieu-coi-kim-son"]], "lodging_zone": "trang_an_hoa_lu", "source": "Tuyến 3 ngày phân vùng rõ (Hoa Lư / Nho Quan / Kim Sơn)"},
    {"id": "R14", "days": 3, "profile": "Nhóm bạn 6 người 3N2Đ ăn uống & chụp ảnh", "persona_ref": "P18", "days_pois": [["co-do-hoa-lu", "tuyet-tinh-coc-am-tien", "trang-an", "pho-co-hoa-lu"], ["tam-coc", "chua-bich-dong", "thung-nham", "pho-tay-tam-coc"], ["hang-mua", "dan-kinh-thien-trang-an", "cho-rong-ninh-binh"]], "lodging_zone": "tam_coc_bich_dong", "source": "Tuyến 3 ngày dày trải nghiệm cho nhóm bạn trẻ"},
    {"id": "R15", "days": 3, "profile": "Lịch sử – làng nghề – văn hoá 3N2Đ (ngày thường)", "persona_ref": "P25", "days_pois": [["bao-tang-ninh-binh", "nui-non-nuoc", "co-do-hoa-lu", "pho-co-hoa-lu"], ["lang-theu-van-lam", "den-thai-vi", "lang-da-ninh-van"], ["nha-tho-da-phat-diem", "den-nguyen-cong-tru", "lang-chieu-coi-kim-son"]], "lodging_zone": "tp_ninh_binh", "source": "Tuyến chuyên đề văn hoá – lịch sử – làng nghề"},
]


def build_100_parse_utterances() -> list[dict[str, Any]]:
    """100 câu tiếng Việt tự nhiên có nhãn `TripRequest` để đo độ chính xác trích xuất (mục tiêu ≥ 90%)."""
    base: list[dict[str, Any]] = [
        # Đủ thông tin + từ lóng tiền tệ / ngày
        {"id": "U001", "text": "Mình với người yêu muốn đi Ninh Bình 2N1Đ ngân sách 3 củ, thích Tràng An và Hang Múa, đi xe máy từ Hà Nội.",
         "expected": {"budget_vnd": 3000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an", "hang-mua"], "transport_mode": "motorbike", "group_type": "cap_doi", "missing_fields": []}},
        {"id": "U002", "text": "Nhà mình 4 người có 2 bé nhỏ, định đi Ninh Bình trong ngày bằng ô tô nhà, tầm 3 triệu, cho đi Tràng An với Cố đô Hoa Lư nhé.",
         "expected": {"budget_vnd": 3000000, "budget_scope": "total", "num_days": 1, "num_people": 4, "num_children": 2, "must_visit": ["trang-an", "co-do-hoa-lu"], "transport_mode": "car", "group_type": "gia_dinh_tre_nho", "missing_fields": []}},
        {"id": "U003", "text": "Nhóm 6 đứa tụi mình đi Ninh Bình 3 ngày 2 đêm, mỗi đứa khoảng 2 triệu rưỡi, thích ăn dê núi với chụp ảnh Hang Múa, tối chơi Phố cổ Hoa Lư.",
         "expected": {"budget_vnd": 2500000, "budget_scope": "per_person", "num_days": 3, "num_people": 6, "must_visit": ["hang-mua", "pho-co-hoa-lu"], "group_type": "nhom_ban", "interests": ["am_thuc", "chup_anh", "giai_tri_dem"], "missing_fields": []}},
        {"id": "U004", "text": "Đưa bố mẹ 65 tuổi đi chùa Bái Đính và Nhà thờ đá Phát Diệm, tổng 4 người đi 2 ngày, thuê xe có tài xế, ngân sách 8tr.",
         "expected": {"budget_vnd": 8000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "num_seniors": 2, "must_visit": ["chua-bai-dinh", "nha-tho-da-phat-diem"], "transport_mode": "rental_car_driver", "group_type": "nguoi_lon_tuoi", "missing_fields": []}},
        {"id": "U005", "text": "Đi một mình 2 ngày bằng tàu hỏa từ Hà Nội, kinh phí khoảng 1tr8, thích chỗ yên tĩnh như Đầm Vân Long với Chùa Bích Động.",
         "expected": {"budget_vnd": 1800000, "budget_scope": "total", "num_days": 2, "num_people": 1, "must_visit": ["dam-van-long", "chua-bich-dong"], "transport_mode": "bus_train", "group_type": "mot_minh", "missing_fields": []}},
        {"id": "U006", "text": "2 vợ chồng ăn chay trường, đi Ninh Bình 2 ngày 1 đêm tầm 4 củ, muốn ghé chùa Bái Đính và Tuyệt Tình Cốc.",
         "expected": {"budget_vnd": 4000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["chua-bai-dinh", "tuyet-tinh-coc-am-tien"], "group_type": "cap_doi", "vegetarian": True, "missing_fields": []}},
        {"id": "U007", "text": "Mình đi 1 ngày cho 2 người, ngân sách 1500k, đi xe khách từ HN, muốn xem vườn chim Thung Nham.",
         "expected": {"budget_vnd": 1500000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["thung-nham"], "transport_mode": "bus_train", "missing_fields": []}},
        {"id": "U008", "text": "Gia đình 5 người đi 3 ngày, ngân sách 12 triệu, muốn đi rừng Cúc Phương và trại bảo tồn gấu, tránh leo Hang Múa vì có ông bà.",
         "expected": {"budget_vnd": 12000000, "budget_scope": "total", "num_days": 3, "num_people": 5, "must_visit": ["vuon-quoc-gia-cuc-phuong", "co-so-bao-ton-gau-ninh-binh"], "avoid": ["hang-mua"], "missing_fields": []}},
        {"id": "U009", "text": "2 đứa đi Tam Cốc mùa lúa chín cuối tháng 5, 2 ngày 3tr5, ở homestay, đi xe limousine.",
         "expected": {"budget_vnd": 3500000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["tam-coc"], "transport_mode": "bus_train", "lodging_pref": "homestay", "missing_fields": []}},
        {"id": "U010", "text": "Nghỉ dưỡng 2N1Đ cho 2 người ở resort Kênh Gà, ngân sách 7 củ, đi ô tô riêng, lịch thong thả thôi nhé.",
         "expected": {"budget_vnd": 7000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["minawa-kenh-ga"], "transport_mode": "car", "lodging_pref": "resort", "pace": "thong_tha", "missing_fields": []}},
        # Thiếu trường bắt buộc (missing_fields)
        {"id": "U011", "text": "Gợi ý giúp mình lịch trình đi Tràng An và Hang Múa 2 ngày nhé.",
         "expected": {"num_days": 2, "must_visit": ["trang-an", "hang-mua"], "missing_fields": ["budget_vnd", "num_people"]}},
        {"id": "U012", "text": "Nhóm mình 4 người muốn đi Ninh Bình, có khoảng 5 triệu.",
         "expected": {"budget_vnd": 5000000, "budget_scope": "total", "num_people": 4, "missing_fields": ["num_days"]}},
        {"id": "U013", "text": "Muốn đi Tam Cốc cuối tuần này 2 ngày 1 đêm với bạn gái.",
         "expected": {"num_days": 2, "num_people": 2, "must_visit": ["tam-coc"], "group_type": "cap_doi", "missing_fields": ["budget_vnd"]}},
        {"id": "U014", "text": "Đi Ninh Bình chơi gì đẹp?",
         "expected": {"missing_fields": ["budget_vnd", "num_days", "num_people"]}},
        {"id": "U015", "text": "Ngân sách 2 triệu mỗi người đi 3 ngày, muốn thăm Cúc Phương.",
         "expected": {"budget_vnd": 2000000, "budget_scope": "per_person", "num_days": 3, "must_visit": ["vuon-quoc-gia-cuc-phuong"], "missing_fields": ["num_people"]}},
        # Địa điểm ngoài phạm vi Ninh Bình cũ -> unmatched_places
        {"id": "U016", "text": "2 người đi 2 ngày tầm 4 triệu, muốn đi Tràng An và Chùa Tam Chúc.",
         "expected": {"budget_vnd": 4000000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an"], "unmatched_places": ["Chùa Tam Chúc"], "missing_fields": []}},
        {"id": "U017", "text": "Nhóm 4 bạn 2N1Đ ngân sách 6 củ, đi Đền Trần Nam Định và Bái Đính.",
         "expected": {"budget_vnd": 6000000, "budget_scope": "total", "num_days": 2, "num_people": 4, "must_visit": ["chua-bai-dinh"], "unmatched_places": ["Đền Trần Nam Định"], "missing_fields": []}},
        {"id": "U018", "text": "Đi 1 ngày 2 người 2 triệu, ghé Phủ Dày và Nhà thờ Phát Diệm.",
         "expected": {"budget_vnd": 2000000, "budget_scope": "total", "num_days": 1, "num_people": 2, "must_visit": ["nha-tho-da-phat-diem"], "unmatched_places": ["Phủ Dày"], "missing_fields": []}},
        {"id": "U019", "text": "2 người đi 2N1Đ 3tr5, thích đi Hạ Long với Tràng An.",
         "expected": {"budget_vnd": 3500000, "budget_scope": "total", "num_days": 2, "num_people": 2, "must_visit": ["trang-an"], "unmatched_places": ["Hạ Long"], "missing_fields": []}},
        {"id": "U020", "text": "Gia đình 3 người 2 ngày 5 triệu, muốn thăm Biển Quất Lâm và Tam Cốc.",
         "expected": {"budget_vnd": 5000000, "budget_scope": "total", "num_days": 2, "num_people": 3, "must_visit": ["tam-coc"], "unmatched_places": ["Biển Quất Lâm"], "missing_fields": []}},
    ]

    # Mở rộng đa dạng thêm 80 câu có cấu trúc tự nhiên (tổng đúng 100 câu) phủ đủ biến thể:
    # từ lóng tiền tệ, số ngày, số người, phương tiện, sở thích, chế độ ăn, địa điểm, thiếu trường
    templates = [
        ("cặp đôi", 2, "cap_doi", "2 người", None),
        ("nhóm 4 bạn", 4, "nhom_ban", "4 bạn", None),
        ("gia đình 3 người có 1 bé", 3, "gia_dinh_tre_nho", "3 người", 1),
        ("đi một mình", 1, "mot_minh", "1 người", None),
        ("nhóm 6 người", 6, "nhom_ban", "6 người", None),
        ("2 vợ chồng", 2, "cap_doi", "2 vợ chồng", None),
        ("đoàn 5 người có 2 bác lớn tuổi", 5, "nguoi_lon_tuoi", "5 người", None),
        ("3 chị em", 3, "nhom_ban", "3 chị em", None),
    ]
    money_forms = [
        ("2 triệu", 2000000, "total"),
        ("3 củ", 3000000, "total"),
        ("4tr5", 4500000, "total"),
        ("1tr2 mỗi người", 1200000, "per_person"),
        ("800k/người", 800000, "per_person"),
        ("5 triệu rưỡi", 5500000, "total"),
        ("1.5 triệu/người", 1500000, "per_person"),
        ("6 củ", 6000000, "total"),
        ("900k/đứa", 900000, "per_person"),
        ("10 triệu", 10000000, "total"),
    ]
    day_forms = [
        ("1 ngày đi sáng về tối", 1),
        ("2N1Đ", 2),
        ("2 ngày 1 đêm", 2),
        ("3 ngày 2 đêm", 3),
        ("3N2Đ", 3),
        ("đi trong ngày", 1),
        ("cuối tuần 2 ngày", 2),
        ("4 ngày 3 đêm", 4),
    ]
    place_pairs = [
        ("Tràng An và Đền Thái Vi", ["trang-an", "den-thai-vi"]),
        ("Tam Cốc, Chùa Bích Động", ["tam-coc", "chua-bich-dong"]),
        ("Hang Múa và Tuyệt Tình Cốc", ["hang-mua", "tuyet-tinh-coc-am-tien"]),
        ("Chùa Bái Đính với Cố đô Hoa Lư", ["chua-bai-dinh", "co-do-hoa-lu"]),
        ("Đầm Vân Long và Chùa Địch Lộng", ["dam-van-long", "chua-dich-long"]),
        ("Vườn quốc gia Cúc Phương", ["vuon-quoc-gia-cuc-phuong"]),
        ("Vườn chim Thung Nham và Phố cổ Hoa Lư", ["thung-nham", "pho-co-hoa-lu"]),
        ("Nhà thờ đá Phát Diệm", ["nha-tho-da-phat-diem"]),
        ("Hồ Đồng Chương và Động Thiên Hà", ["ho-dong-chuong", "dong-thien-ha"]),
        ("Thung Ui Đàn Kính Thiên và Núi Non Nước", ["dan-kinh-thien-trang-an", "nui-non-nuoc"]),
    ]
    modes = [
        ("đi xe máy", "motorbike"),
        ("đi ô tô nhà", "car"),
        ("thuê xe có tài xế", "rental_car_driver"),
        ("đi tàu hỏa từ ga Hà Nội", "bus_train"),
        ("đi xe limousine", "bus_train"),
    ]
    extras = [
        ("", {}),
        (", mình ăn chay nhé", {"vegetarian": True}),
        (", thích chụp ảnh với ẩm thực", {"interests": ["chup_anh", "am_thuc"]}),
        (", đi thong thả không cần vội", {"pace": "thong_tha"}),
        (", muốn ở homestay gần Tam Cốc", {"lodging_pref": "homestay"}),
        (", thích đi lịch dày cho bõ công", {"pace": "day"}),
        (", tránh Chùa Bái Đính vì đã đi rồi", {"avoid": ["chua-bai-dinh"]}),
        (", thích tìm hiểu lịch sử và làng nghề", {"interests": ["lich_su", "lang_nghe"]}),
    ]

    idx = 21
    for i in range(80):
        t_lbl, n_ppl, gtype, _, n_child = templates[i % len(templates)]
        m_txt, m_val, m_scope = money_forms[(i * 3) % len(money_forms)]
        d_txt, n_days = day_forms[(i * 5) % len(day_forms)]
        p_txt, p_ids = place_pairs[(i * 7) % len(place_pairs)]
        md_txt, md_code = modes[(i * 2) % len(modes)]
        ex_txt, ex_dict = extras[i % len(extras)]

        # Cứ mỗi 10 câu tạo 1 câu thiếu 1 trường bắt buộc để test missing_fields
        if i % 10 == 9:
            text = f"Mình định đi Ninh Bình {d_txt} cho {t_lbl}, {md_txt}, ghé {p_txt}{ex_txt}."
            exp: dict[str, Any] = {
                "num_days": n_days,
                "num_people": n_ppl,
                "must_visit": p_ids,
                "transport_mode": md_code,
                "group_type": gtype,
                "missing_fields": ["budget_vnd"],
            }
        elif i % 10 == 8:
            text = f"Ngân sách tầm {m_txt} cho {t_lbl}, {md_txt}, muốn đi {p_txt}{ex_txt}."
            exp = {
                "budget_vnd": m_val,
                "budget_scope": m_scope,
                "num_people": n_ppl,
                "must_visit": p_ids,
                "transport_mode": md_code,
                "group_type": gtype,
                "missing_fields": ["num_days"],
            }
        else:
            text = f"Lập lịch Ninh Bình {d_txt} cho {t_lbl}, kinh phí {m_txt}, {md_txt}, muốn đi {p_txt}{ex_txt}."
            exp = {
                "budget_vnd": m_val,
                "budget_scope": m_scope,
                "num_days": n_days,
                "num_people": n_ppl,
                "must_visit": p_ids,
                "transport_mode": md_code,
                "group_type": gtype,
                "missing_fields": [],
            }
        if n_child:
            exp["num_children"] = n_child
        exp.update(ex_dict)
        base.append({"id": f"U{idx:03d}", "text": text, "expected": exp})
        idx += 1

    return base


def main() -> None:
    # 1. Xác thực toàn bộ 40 persona bằng Pydantic TripRequest
    for p in PERSONAS:
        TripRequest.model_validate(p["trip_request"])
    OUT_PERSONAS.parent.mkdir(parents=True, exist_ok=True)
    OUT_PERSONAS.write_text(yaml.safe_dump({"items": PERSONAS}, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # 2. Lưu 15 lịch trình tham chiếu
    OUT_REFS.parent.mkdir(parents=True, exist_ok=True)
    OUT_REFS.write_text(yaml.safe_dump({"items": REFERENCE_ITINERARIES}, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # 3. Lưu 100 câu parse test (và xác thực các trường trong expected)
    utts = build_100_parse_utterances()
    for u in utts:
        TripRequest.model_validate(u["expected"])
    OUT_PARSE.parent.mkdir(parents=True, exist_ok=True)
    OUT_PARSE.write_text(yaml.safe_dump({"items": utts}, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # 4. Nạp 40 persona vào bảng PostgreSQL `persona_test_case`
    ref_by_p = {r["persona_ref"]: r for r in REFERENCE_ITINERARIES if r.get("persona_ref")}
    with get_conn() as conn, conn.cursor() as cur:
        for p in PERSONAS:
            ref = ref_by_p.get(p["id"])
            cur.execute(
                """
                INSERT INTO persona_test_case (id, title, category, trip_request, expect_feasible, reference_itinerary, reference_source)
                VALUES (%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s)
                ON CONFLICT (id) DO UPDATE SET
                    title=EXCLUDED.title, category=EXCLUDED.category, trip_request=EXCLUDED.trip_request,
                    expect_feasible=EXCLUDED.expect_feasible, reference_itinerary=EXCLUDED.reference_itinerary,
                    reference_source=EXCLUDED.reference_source
                """,
                (
                    p["id"], p["title"], p["category"],
                    json.dumps(p["trip_request"], ensure_ascii=False),
                    p["expect_feasible"],
                    json.dumps(ref, ensure_ascii=False) if ref else None,
                    ref["source"] if ref else None,
                ),
            )
        conn.commit()
    print(f"Đã tạo & nạp DB: {len(PERSONAS)} personas, {len(REFERENCE_ITINERARIES)} lịch tham chiếu, {len(utts)} câu parse test.")


if __name__ == "__main__":
    main()
