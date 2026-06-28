# -*- coding: utf-8 -*-
"""
高考后留学数据库 — 基础数据预填充
数据来源：QS/THE排名、各国教育官网、各大学官网
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.db_conn import DBConn

# ============================================================
# 海外院校基础数据 — 接受高考成绩的主流院校
# ============================================================

OVERSEAS_UNIVERSITIES = [
    # ===== 澳大利亚 =====
    {
        "university_name": "澳大利亚国立大学 (ANU)",
        "university_name_en": "Australian National University",
        "country": "澳大利亚",
        "city": "堪培拉",
        "qs_rank_2026": "30",
        "qs_rank_2025": "30",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分的70%-92%（专业不同要求不同）",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "80+",
        "tuition_year_min": "25",
        "tuition_year_max": "35",
        "living_cost_year": "10-15",
        "total_cost_4year": "140-200",
        "application_deadline_fall": "12月-1月（S1入学）/ 5月-6月（S2入学）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2-3年工签",
        "website_url": "https://www.anu.edu.au",
        "source_url": "https://www.anu.edu.au/study/apply/international-applications"
    },
    {
        "university_name": "悉尼大学 (USYD)",
        "university_name_en": "The University of Sydney",
        "country": "澳大利亚",
        "city": "悉尼",
        "qs_rank_2026": "18",
        "qs_rank_2025": "18",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分的65%-80%（专业不同）",
        "ielts_requirement": "6.5-7.0",
        "toefl_requirement": "85+",
        "tuition_year_min": "28",
        "tuition_year_max": "38",
        "living_cost_year": "12-18",
        "total_cost_4year": "160-224",
        "application_deadline_fall": "1月31日（S1）/ 6月25日（S2）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2-3年工签",
        "website_url": "https://www.sydney.edu.au",
        "source_url": "https://www.sydney.edu.au/study/international-students.html"
    },
    {
        "university_name": "新南威尔士大学 (UNSW)",
        "university_name_en": "University of New South Wales",
        "country": "澳大利亚",
        "city": "悉尼",
        "qs_rank_2026": "19",
        "qs_rank_2025": "19",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分的70%-90%",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "90+",
        "tuition_year_min": "26",
        "tuition_year_max": "36",
        "living_cost_year": "12-18",
        "total_cost_4year": "152-216",
        "application_deadline_fall": "11月30日（T1）/ 3月31日（T2）/ 7月31日（T3）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2-3年工签",
        "website_url": "https://www.unsw.edu.au",
        "source_url": "https://www.unsw.edu.au/study/international-students"
    },
    {
        "university_name": "蒙纳士大学 (Monash)",
        "university_name_en": "Monash University",
        "country": "澳大利亚",
        "city": "墨尔本",
        "qs_rank_2026": "37",
        "qs_rank_2025": "37",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分的60%-80%",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "79+",
        "tuition_year_min": "23",
        "tuition_year_max": "33",
        "living_cost_year": "10-15",
        "total_cost_4year": "132-192",
        "application_deadline_fall": "滚动录取，建议提前6个月",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2-3年工签",
        "website_url": "https://www.monash.edu",
        "source_url": "https://www.monash.edu/study/international"
    },

    # ===== 英国 =====
    {
        "university_name": "伯明翰大学",
        "university_name_en": "University of Birmingham",
        "country": "英国",
        "city": "伯明翰",
        "qs_rank_2026": "80",
        "qs_rank_2025": "80",
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分的80%以上+高中均分85%",
        "gaokao_score_detail": "需满足各科要求，数学相关专业对数学成绩有要求",
        "ielts_requirement": "6.0-7.0",
        "toefl_requirement": "80+",
        "tuition_year_min": "20",
        "tuition_year_max": "28",
        "living_cost_year": "10-15",
        "total_cost_4year": "120-172",
        "application_deadline_fall": "1月25日（UCAS常规截止）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2年毕业生工签",
        "website_url": "https://www.birmingham.ac.uk",
        "source_url": "https://www.birmingham.ac.uk/international/students/country/china"
    },
    {
        "university_name": "格拉斯哥大学",
        "university_name_en": "University of Glasgow",
        "country": "英国",
        "city": "格拉斯哥",
        "qs_rank_2026": "78",
        "qs_rank_2025": "78",
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考成绩80%以上（部分专业要求更高）",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "90+",
        "tuition_year_min": "19",
        "tuition_year_max": "26",
        "living_cost_year": "8-12",
        "total_cost_4year": "108-152",
        "application_deadline_fall": "1月25日（UCAS）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获2年毕业生工签",
        "website_url": "https://www.gla.ac.uk",
        "source_url": "https://www.gla.ac.uk/international/country/china/"
    },

    # ===== 加拿大 =====
    {
        "university_name": "多伦多大学",
        "university_name_en": "University of Toronto",
        "country": "加拿大",
        "city": "多伦多",
        "qs_rank_2026": "25",
        "qs_rank_2025": "25",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "建议一本线以上+高中均分85%+会考成绩",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "100+",
        "tuition_year_min": "28",
        "tuition_year_max": "40",
        "living_cost_year": "10-15",
        "total_cost_4year": "152-220",
        "application_deadline_fall": "1月15日（建议11月初完成）",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获3年工签",
        "website_url": "https://www.utoronto.ca",
        "source_url": "https://future.utoronto.ca/apply/international-students/"
    },
    {
        "university_name": "英属哥伦比亚大学 (UBC)",
        "university_name_en": "University of British Columbia",
        "country": "加拿大",
        "city": "温哥华",
        "qs_rank_2026": "38",
        "qs_rank_2025": "38",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "一本线以上+高中均分84%+会考成绩",
        "ielts_requirement": "6.5（单项不低于6.0）",
        "toefl_requirement": "90+",
        "tuition_year_min": "26",
        "tuition_year_max": "36",
        "living_cost_year": "10-15",
        "total_cost_4year": "144-204",
        "application_deadline_fall": "1月15日",
        "has_scholarship": 1,
        "post_study_work_policy": "本科毕业可获3年工签",
        "website_url": "https://www.ubc.ca",
        "source_url": "https://you.ubc.ca/applying-ubc/international/"
    },

    # ===== 香港 =====
    {
        "university_name": "香港大学 (HKU)",
        "university_name_en": "The University of Hong Kong",
        "country": "中国香港",
        "city": "香港",
        "qs_rank_2026": "17",
        "qs_rank_2025": "17",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "超一本线130分+英语130分+面试",
        "gaokao_score_detail": "参考位次：全省前0.1%",
        "ielts_requirement": "6.5",
        "toefl_requirement": "93+",
        "tuition_year_min": "18",
        "tuition_year_max": "22",
        "living_cost_year": "8-12",
        "total_cost_4year": "104-136",
        "application_deadline_fall": "6月28日（内地高考生）",
        "has_scholarship": 1,
        "scholarship_info": "全额奖学金覆盖学费+生活费",
        "post_study_work_policy": "IANG签证留港工作",
        "website_url": "https://www.hku.hk",
        "source_url": "https://admissions.hku.hk/apply/mainland-gaokao"
    },
    {
        "university_name": "香港中文大学 (CUHK)",
        "university_name_en": "The Chinese University of Hong Kong",
        "country": "中国香港",
        "city": "香港",
        "qs_rank_2026": "36",
        "qs_rank_2025": "36",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "超一本线100分+英语130分",
        "ielts_requirement": "6.0",
        "toefl_requirement": "80+",
        "tuition_year_min": "14.5",
        "tuition_year_max": "18",
        "living_cost_year": "8-12",
        "total_cost_4year": "90-120",
        "application_deadline_fall": "通过全国统一招生（提前批）",
        "has_scholarship": 1,
        "post_study_work_policy": "IANG签证留港工作",
        "website_url": "https://www.cuhk.edu.hk",
        "source_url": "https://admission.cuhk.edu.hk/mainland/"
    },
    {
        "university_name": "香港科技大学 (HKUST)",
        "university_name_en": "The Hong Kong University of Science and Technology",
        "country": "中国香港",
        "city": "香港",
        "qs_rank_2026": "47",
        "qs_rank_2025": "47",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "超一本线100分+英语130分+面试",
        "ielts_requirement": "6.0",
        "toefl_requirement": "80+",
        "tuition_year_min": "17",
        "tuition_year_max": "20",
        "living_cost_year": "8-12",
        "total_cost_4year": "100-128",
        "application_deadline_fall": "6月11日",
        "has_scholarship": 1,
        "post_study_work_policy": "IANG签证留港工作",
        "website_url": "https://www.hkust.edu.hk",
        "source_url": "https://join.hkust.edu.hk/admissions/international"
    },

    # ===== 澳门 =====
    {
        "university_name": "澳门大学",
        "university_name_en": "University of Macau",
        "country": "中国澳门",
        "city": "澳门",
        "qs_rank_2026": "245",
        "qs_rank_2025": "245",
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "一本线以上+英语110分",
        "ielts_requirement": "6.0",
        "tuition_year_min": "10",
        "tuition_year_max": "12",
        "living_cost_year": "5-8",
        "total_cost_4year": "60-80",
        "application_deadline_fall": "6月26日",
        "has_scholarship": 1,
        "post_study_work_policy": "可申请留澳工作",
        "website_url": "https://www.um.edu.mo",
        "source_url": "https://reg.um.edu.mo/admissions/mainland/"
    },

    # ===== 新加坡 =====
    {
        "university_name": "新加坡国立大学 (NUS)",
        "university_name_en": "National University of Singapore",
        "country": "新加坡",
        "city": "新加坡",
        "qs_rank_2026": "8",
        "qs_rank_2025": "8",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "超一本线100-150分+英语优异",
        "gaokao_score_detail": "参考位次：全省前0.05%",
        "ielts_requirement": "6.5",
        "toefl_requirement": "92+",
        "tuition_year_min": "15",
        "tuition_year_max": "22",
        "living_cost_year": "8-12",
        "total_cost_4year": "92-136",
        "application_deadline_fall": "2月28日（部分专业1月截止）",
        "has_scholarship": 1,
        "post_study_work_policy": "毕业后可申请工作准证",
        "website_url": "https://www.nus.edu.sg",
        "source_url": "https://www.nus.edu.sg/oam/admissions/international"
    },
    {
        "university_name": "南洋理工大学 (NTU)",
        "university_name_en": "Nanyang Technological University",
        "country": "新加坡",
        "city": "新加坡",
        "qs_rank_2026": "15",
        "qs_rank_2025": "15",
        "is_top50": 1,
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "超一本线100-150分+英语优异",
        "ielts_requirement": "6.0",
        "toefl_requirement": "90+",
        "tuition_year_min": "15",
        "tuition_year_max": "20",
        "living_cost_year": "8-12",
        "total_cost_4year": "92-128",
        "application_deadline_fall": "1月-3月（按专业）",
        "has_scholarship": 1,
        "post_study_work_policy": "毕业后可申请工作准证",
        "website_url": "https://www.ntu.edu.sg",
        "source_url": "https://www.ntu.edu.sg/admissions/undergraduate"
    },

    # ===== 马来西亚（性价比路线） =====
    {
        "university_name": "马来亚大学 (UM)",
        "university_name_en": "Universiti Malaya",
        "country": "马来西亚",
        "city": "吉隆坡",
        "qs_rank_2026": "60",
        "qs_rank_2025": "60",
        "is_top100": 1,
        "accepts_gaokao": 1,
        "gaokao_score_requirement": "高考总分65%以上",
        "ielts_requirement": "5.5-6.0",
        "toefl_requirement": "80+",
        "tuition_year_min": "2",
        "tuition_year_max": "5",
        "living_cost_year": "3-5",
        "total_cost_4year": "20-40",
        "application_deadline_fall": "滚动录取",
        "has_scholarship": 1,
        "post_study_work_policy": "可申请留马工作",
        "website_url": "https://www.um.edu.my",
        "source_url": "https://www.um.edu.my/admission/international"
    },
]

# ============================================================
# 留学路径方案预填充
# ============================================================

STUDY_ABROAD_PATHS = [
    # 澳大利亚
    {
        "path_name": "澳洲八校高考直录",
        "path_type": "direct",
        "country": "澳大利亚",
        "budget_min": "25",
        "budget_max": "38",
        "budget_total_4year": "140-200",
        "gaokao_score_min": "一本线以上(总分的60%-90%)",
        "language_min": "雅思6.5",
        "difficulty": "medium",
        "pros": "QS排名高,工签政策友好,移民路径明确,气候宜人",
        "cons": "费用较高,距离远,部分专业录取门槛高",
        "example_universities": "悉尼大学,新南威尔士大学,蒙纳士大学,澳国立大学",
        "timeline_json": '{"高考前":{"3-5月":"递交申请(可用高中成绩)","5-6月":"备考雅思"},"高考后":{"6-7月":"补交高考成绩","7-8月":"换无条件offer+签证","次年2月":"入学(S1)或7月入学(S2)"}}',
        "preparation_months": "6",
        "source_url": "https://www.studyAustralia.gov.au"
    },
    {
        "path_name": "澳洲预科(Foundation)转本科",
        "path_type": "foundation",
        "country": "澳大利亚",
        "budget_min": "25",
        "budget_max": "35",
        "budget_total_4year": "160-200",
        "gaokao_score_min": "仅需高二/高三成绩",
        "language_min": "雅思5.5",
        "difficulty": "low",
        "pros": "入学门槛低,稳步过渡,无需高考成绩,语言适应期",
        "cons": "多读1年,总费用增加,通过率不是100%",
        "example_universities": "悉尼大学Taylors College, UNSW Global, Monash College",
        "timeline_json": '{"高考前":{"3-5月":"申请预科课程","5-6月":"备考雅思"},"高考后":{"6-8月":"拿到预科offer+签证","9-10月":"入学预科","次年":"预科通过后升读本科大一"}}',
        "preparation_months": "4",
        "source_url": "https://www.studyAustralia.gov.au"
    },

    # 英国
    {
        "path_name": "英国高校高考直录",
        "path_type": "direct",
        "country": "英国",
        "budget_min": "20",
        "budget_max": "30",
        "budget_total_4year": "120-172",
        "gaokao_score_min": "高考总分80%以上",
        "language_min": "雅思6.0-7.0",
        "difficulty": "high",
        "pros": "学制短(3年),教育质量高,QS排名靠前",
        "cons": "高考直录院校有限,费用高,毕业后留英难度大",
        "example_universities": "伯明翰大学,格拉斯哥大学,卡迪夫大学,莱斯特大学",
        "timeline_json": '{"高考前":{"5月":"确定目标院校清单"},"高考后":{"6-7月":"提交UCAS申请+雅思成绩","8月":"换CAS+签证","9月":"入学"}}',
        "preparation_months": "3",
        "source_url": "https://www.ucas.com"
    },
    {
        "path_name": "英国预科(Foundation/International Year One)",
        "path_type": "foundation",
        "country": "英国",
        "budget_min": "22",
        "budget_max": "30",
        "budget_total_4year": "110-150",
        "gaokao_score_min": "高二/高三成绩即可",
        "language_min": "雅思5.0-5.5",
        "difficulty": "low",
        "pros": "入学灵活,门槛低,桥梁课程过渡,多校选择",
        "cons": "多读1年,预科通过率不是100%,总费用增加",
        "example_universities": "INTO(曼大/纽卡), Study Group(杜伦/谢菲/利兹), Kaplan(格拉斯哥/诺丁汉)",
        "timeline_json": '{"高考前":{"4-6月":"申请预科课程"},"高考后":{"7-8月":"拿到offer+签证","9月":"入学预科","次年":"预科通过后升读本科大一"}}',
        "preparation_months": "3",
        "source_url": "https://www.ucas.com"
    },

    # 香港
    {
        "path_name": "香港八大高考直录",
        "path_type": "direct",
        "country": "中国香港",
        "budget_min": "15",
        "budget_max": "25",
        "budget_total_4year": "80-128",
        "gaokao_score_min": "超一本线100-130分+英语130+",
        "language_min": "英语130分(高考)/雅思6.0-6.5",
        "difficulty": "high",
        "pros": "国际化环境,学历认可度高,留港就业便利,离家近",
        "cons": "竞争激烈(全省前0.1-1%),学费逐年上涨,生活成本高",
        "example_universities": "香港大学,香港中文大学,香港科技大学,香港理工大学,香港城市大学",
        "timeline_json": '{"高考前":{"3-5月":"港大/港科大/港理大自主申请","5月":"准备面试"},"高考后":{"6月下旬":"出分后补交成绩+面试","7月初":"收到录取通知","8-9月":"办理签证+入学"}}',
        "preparation_months": "3",
        "source_url": "https://www.studyinhongkong.edu.hk"
    },

    # 澳门
    {
        "path_name": "澳门高校高考直录",
        "path_type": "direct",
        "country": "中国澳门",
        "budget_min": "8",
        "budget_max": "15",
        "budget_total_4year": "60-80",
        "gaokao_score_min": "一本线以上/二本线以上(学校不同)",
        "language_min": "英语110分(高考)/雅思5.5-6.0",
        "difficulty": "low-medium",
        "pros": "费用低,距离近,录取门槛相对灵活,保底选项优质",
        "cons": "院校知名度不如港校,部分专业质量参差",
        "example_universities": "澳门大学,澳门科技大学,澳门理工大学,澳门城市大学",
        "timeline_json": '{"高考前":{"5-6月":"递交网申"},"高考后":{"6月下旬":"补交高考成绩","7月":"收到录取通知","8月":"办理通行证+入学"}}',
        "preparation_months": "2",
        "source_url": "https://www.um.edu.mo"
    },

    # 新加坡
    {
        "path_name": "新加坡公立大学高考直录",
        "path_type": "direct",
        "country": "新加坡",
        "budget_min": "15",
        "budget_max": "25",
        "budget_total_4year": "80-128",
        "gaokao_score_min": "超一本线100分+英语优异(全省前0.1%)",
        "language_min": "雅思6.5/托福92+",
        "difficulty": "very_high",
        "pros": "QS排名极高(NUS全球前10),亚洲教育中心,就业机会好",
        "cons": "录取难度极大,名额极少,生活成本高",
        "example_universities": "新加坡国立大学,南洋理工大学,新加坡管理大学",
        "timeline_json": '{"高考当年1-2月":"提交申请+雅思成绩","3-5月":"面试(如有)","5-7月":"出结果","8月":"入学"}}',
        "preparation_months": "12",
        "source_url": "https://www.nus.edu.sg/oam"
    },

    # 马来西亚
    {
        "path_name": "马来西亚高校高考直录（性价比路线）",
        "path_type": "direct",
        "country": "马来西亚",
        "budget_min": "3",
        "budget_max": "8",
        "budget_total_4year": "20-40",
        "gaokao_score_min": "本科线以上/高中毕业",
        "language_min": "雅思5.5",
        "difficulty": "low",
        "pros": "费用极低,部分高校QS排名不错(马来亚大学Top60),英语授课,双联课程可转英美澳",
        "cons": "回国认可度有限,发展机会不如发达国家",
        "example_universities": "马来亚大学,马来西亚理科大学,马来西亚博特拉大学,泰莱大学",
        "timeline_json": '{"高考前":{"4-5月":"申请"},"高考后":{"6-7月":"补交材料+语言成绩","8-9月":"入学"},{"提示":"马来西亚多数大学每年有多次入学机会(2月/7月/9月)"}}',
        "preparation_months": "3",
        "source_url": "https://www.um.edu.my"
    },

    # 曲线路径：国内本→海外硕
    {
        "path_name": "国内本→香港硕（曲线最优路径）",
        "path_type": "postgrad",
        "country": "中国香港",
        "budget_min": "20",
        "budget_max": "35",
        "budget_total_4year": "国内本费用+60-80万(硕士)",
        "gaokao_score_min": "国内本科按正常录取",
        "language_min": "雅思6.5+",
        "difficulty": "medium",
        "pros": "硕士阶段享受港校国际化资源,费用较本科四年留港低,HK硕士1年制性价比高",
        "cons": "本科阶段需保持GPA3.5+,需要提前规划科研/实习",
        "example_universities": "香港大学,香港中文大学,香港科技大学",
        "timeline_json": '{"大一大二":"保持GPA 3.5+,备考雅思/托福","大二暑假":"海外暑校/科研项目","大三上学期":"确定目标院校+方向,GRE/GMAT(如需要)","大三暑假":"科研/实习+准备文书","大四上学期":"9-12月提交申请","大四下学期":"2-4月出结果,确认offer"}}',
        "preparation_months": "36",
        "source_url": "https://www.studyinhongkong.edu.hk"
    },
    {
        "path_name": "国内本→英硕（1年制性价比）",
        "path_type": "postgrad",
        "country": "英国",
        "budget_min": "30",
        "budget_max": "45",
        "budget_total_4year": "国内本费用+35-45万(硕士1年)",
        "gaokao_score_min": "国内本科按正常录取",
        "language_min": "雅思6.5-7.0",
        "difficulty": "medium",
        "pros": "硕士1年制,时间效率极高,QS名校多,接受跨专业申请",
        "cons": "1年制对能力要求高,留英工作难度大,费用集中",
        "example_universities": "UCL,帝国理工,爱丁堡大学,曼彻斯特大学,华威大学",
        "timeline_json": '{"大一大二":"保持GPA 85%+,备考雅思","大三":"确定院校清单,准备Personal Statement","大三暑假":"实习/科研","大四上学期":"9-12月提交申请","大四下学期":"1-3月出结果,确认offer,签证"}}',
        "preparation_months": "36",
        "source_url": "https://www.ucas.com"
    },
    {
        "path_name": "国内本→美硕（科研导向）",
        "path_type": "postgrad",
        "country": "美国",
        "budget_min": "35",
        "budget_max": "60",
        "budget_total_4year": "国内本费用+70-120万(硕士2年)",
        "gaokao_score_min": "国内本科按正常录取",
        "language_min": "托福100+/雅思7.0+GRE 320+",
        "difficulty": "high",
        "pros": "全球最优质教育资源,科研机会多,就业市场大(STEM OPT 3年)",
        "cons": "费用最高,竞争最激烈,需要强科研/实习背景,签证不确定性",
        "example_universities": "斯坦福,MIT,伯克利,CMU,密歇根大学,UIUC",
        "timeline_json": '{"大一大二":"保持GPA 3.7+,备考托福+GRE","大二暑假":"第一段科研/实习","大三":"确定研究方向+选校","大三暑假":"暑研(美国)或个人项目","大四上学期":"9-12月提交申请+套磁","大四下学期":"1-4月出结果,确认offer,签证"}}',
        "preparation_months": "42",
        "source_url": "https://educationusa.state.gov"
    },
]


def seed_overseas(db_path=None):
    """预填充留学数据库"""
    db = DBConn(db_path)

    if not db.tableExists('overseas_university'):
        db.initSchema()

    # 填充海外院校
    inserted_uni = 0
    for uni in OVERSEAS_UNIVERSITIES:
        try:
            db.insertOrReplace('overseas_university', uni)
            inserted_uni += 1
            print(f"  ✓ {uni['university_name']}")
        except Exception as e:
            print(f"  ✗ {uni['university_name']}: {e}")

    print(f"\n海外院校数据填充完成：{inserted_uni}/{len(OVERSEAS_UNIVERSITIES)} 条")

    # 填充留学路径
    inserted_path = 0
    for path in STUDY_ABROAD_PATHS:
        try:
            db.insertOrReplace('study_abroad_path', path)
            inserted_path += 1
            print(f"  ✓ {path['path_name']}")
        except Exception as e:
            print(f"  ✗ {path['path_name']}: {e}")

    print(f"留学路径数据填充完成：{inserted_path}/{len(STUDY_ABROAD_PATHS)} 条")

    db.close()
    return inserted_uni, inserted_path


if __name__ == '__main__':
    seed_overseas()
