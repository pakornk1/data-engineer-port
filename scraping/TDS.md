จัดให้ครับ นี่คือเอกสาร **Technical Design Specifications (TDS) ฉบับสมบูรณ์ (Full Version)** ที่รวมทั้ง 2 ระบบ (Research Report โฉมใหม่ และ Policy Brief) ไว้ในฉบับเดียว คุณสามารถ Copy ข้อความตั้งแต่บรรทัดด้านล่างนี้ ไปส่งให้ทีม Developer เพื่อเริ่มงาน (Build Phase) ได้เลยครับ!

---

# Technical Design Specifications (TDS): HITAP Website Scraper Project

## 1. Project Overview & Scope
**วัตถุประสงค์:** พัฒนาชุดคำสั่ง (Python Scripts) เพื่อดึงข้อมูลเอกสารเผยแพร่จากเว็บไซต์ HITAP โดยแบ่งออกเป็น 2 ระบบย่อย ได้แก่:
1.  **Research Report Scraper:** ดึงข้อมูลรายงานการวิจัยฉบับสมบูรณ์ พร้อมเจาะลึก (Deep Dive) เข้าไปดึงรายชื่อนักวิจัยจากหน้ารายละเอียด
2.  **Policy Brief Scraper:** ดึงข้อมูลเอกสาร Policy Brief จากหน้ารวมรายการ

**ขอบเขตข้อมูล (Data Scope):** ดึงข้อมูลย้อนหลังตั้งแต่ปี พ.ศ. 2555 ถึง 2569

## 2. Technology Stack & Core Standards
*   **Language:** Python 3.8+
*   **Libraries:** `requests`, `bs4` (BeautifulSoup4), `csv`, `logging`, `time`, `random`, `urllib.parse`
*   **Core Standards (มาตรฐานที่ใช้ร่วมกันทั้ง 2 ระบบ):**
    *   **User-Agent:** ตั้งค่า HTTP Header จำลองเป็น Google Chrome (Windows) เสมอ เพื่อลดความเสี่ยงในการถูก Block
    *   **Rate Limiting:** ใช้ `time.sleep(random.uniform(1, 3))` เพื่อสุ่มหน่วงเวลา 1-3 วินาที ในทุกๆ รอบของการยิง Request (สำคัญมากสำหรับ Module 1 ที่มีการยิง Request จำนวนมาก)
    *   **Retry Mechanism:** หากเกิด Connection Error หรือ Timeout ให้พยายามยิง Request ซ้ำ (Retry) สูงสุด 3 ครั้ง (เว้นระยะ 2 วินาที) หากยังล้มเหลวให้ข้าม (Skip) พร้อมบันทึก Log
    *   **Absolute URL:** ลิงก์ทั้งหมดที่ดึงมาได้แบบ Relative Path (เช่น `/wp-json/...`) ต้องนำมาต่อกับ Base URL (`https://www.hitap.net`) เสมอ
    *   **CSV Encoding:** ใช้ `utf-8-sig` (UTF-8 with BOM) เพื่อให้รองรับภาษาไทยใน Microsoft Excel อย่างสมบูรณ์

## 3. Directory Structure
```text
project_root/
│
└── scraping/
    ├── scraper_research_report.py    # Script สำหรับดึงข้อมูล Research Report (Module 1)
    ├── scraper_policy_brief.py       # Script สำหรับดึงข้อมูล Policy Brief (Module 2)
    ├── hitap_research_report.csv     # Output: ข้อมูล Research Report
    ├── hitap_policy_brief.csv        # Output: ข้อมูล Policy Brief
    └── scraping_error.log            # รวม Log การทำงานและ Error ของทั้ง 2 Script
```

---

## 4. Module 1: Research Report Scraper (2-Level Scraping)

### 4.1 Target URL & Scope
*   **List URL:** `https://www.hitap.net/th/research-report/?years={year}&pp={page}`
*   **Scope:** วนลูป `year` ตั้งแต่ 2555 ถึง 2569 และวนลูป `page` แบบ Dynamic (เริ่มจาก 1 ไปเรื่อยๆ จนกว่าจะไม่พบ Card ข้อมูล)

### 4.2 HTML Parsing Logic
ใช้เทคนิค **2-Level Scraping** ในการดึงข้อมูล:

**Level 1: หน้า List Page (รายการ Card)**
ค้นหา `<div class="card">` ทั้งหมดในหน้าเว็บ และวนลูปดึงข้อมูลย่อย:
1.  `published_date`: หา `<div class="edition">` ดึง Text และใช้ `.strip()` เพื่อลบช่องว่าง (เช่น `"มีนาคม 2569"`)
2.  `title`: หา `<div class="title">` ดึง Text และใช้ `.strip()`
3.  `download_url`: หา Tag `<a>` ที่มี Attribute `href` เริ่มต้นด้วย `/wp-json/doc/v1/dl` (แปลงเป็น Absolute URL)
4.  `detail_url`: หา Tag `<a>` ที่มี Attribute `style="position: absolute; inset: 0; z-index: 1;"` เพื่อดึงลิงก์ของหน้ารายละเอียด (แปลงเป็น Absolute URL)

**Level 2: หน้า Detail Page (เจาะลึกหารายชื่อนักวิจัย)**
นำ `detail_url` ที่ได้จาก Level 1 มายิง HTTP GET Request เพื่อเข้าไปสกัดข้อมูล:
5.  `researcher`: 
    *   ค้นหา `<div class="container">` ที่มีคำว่า `<h4>งานวิจัยที่เกี่ยวข้อง</h4>`
    *   ค้นหา `<div class="researcher-name">` ที่อยู่ภายใต้ส่วนนั้น
    *   ดึง Text ออกมา ทำการ `.strip()` ลบการขึ้นบรรทัดใหม่และช่องว่างส่วนเกิน
    *   *Edge Case 1:* หากใน 1 หน้ารายละเอียด มี "งานวิจัยที่เกี่ยวข้อง" มากกว่า 1 งาน ให้ดึงชื่อนักวิจัยทั้งหมดมาต่อกันด้วยเครื่องหมาย ` | ` (Pipe)
    *   *Edge Case 2:* หากไม่พบส่วนงานวิจัยที่เกี่ยวข้อง หรือไม่มีชื่อนักวิจัย ให้ใส่ `"N/A"`

### 4.3 Output Schema (hitap_research_report.csv)
| Column Name | Data Type | Description | Example |
| :--- | :--- | :--- | :--- |
| `year` | Integer | ปี พ.ศ. (ได้จากตัวแปรใน Loop) | `2569` |
| `published_date` | String | เดือนและปีที่เผยแพร่ (จาก Card) | `มีนาคม 2569` |
| `title` | String | ชื่องานวิจัย | `Final Report: Coordinated...` |
| `researcher` | String | รายชื่อนักวิจัย (จากหน้า Detail) | `Zin Nwe Win, ชญาพัช ราชาตัน...` |
| `detail_url` | String | ลิงก์หน้ารายละเอียดงานวิจัย | `https://www.hitap.net/th/document/...` |
| `download_url` | String | ลิงก์ดาวน์โหลดไฟล์ PDF | `https://www.hitap.net/wp-json/doc...` |

### 4.4 Execution Flow (Module 1)
1. เตรียมไฟล์ CSV พร้อมเขียน Header
2. **[Loop ปี]** วนลูป `year` ตั้งแต่ 2555 ถึง 2569
3. **[Loop หน้า]** กำหนด `page = 1` และวนลูป:
    *   ยิง Request ไปที่ List URL
    *   ค้นหา `<div class="card">` ทั้งหมด
    *   *Break Condition:* หากไม่พบ Card เลย ให้หยุด Loop หน้า (Break) แล้วขึ้นปีถัดไป
    *   **[Loop Card]** หากพบ Card ให้วนลูปทีละ Card:
        *   สกัดข้อมูล Level 1 (`published_date`, `title`, `download_url`, `detail_url`)
        *   หน่วงเวลา 1-2 วินาที (ป้องกัน IP Block)
        *   ยิง Request ไปที่ `detail_url` (Level 2)
        *   สกัดข้อมูล `researcher` จากหน้า Detail
        *   เขียนข้อมูลทั้งหมดลง CSV 1 แถว
        *   หน่วงเวลา 1-2 วินาที (ก่อนไป Card ถัดไป)
    *   เพิ่มค่า `page += 1` แล้ววนซ้ำ Loop หน้าเพื่อทำหน้าถัดไป

---

## 5. Module 2: Policy Brief Scraper

### 5.1 Target URL & Scope
*   **URL:** `https://www.hitap.net/th/policy-brief/?years={year}&pp={page}`
*   **Scope:** วนลูป `year` ตั้งแต่ 2555 ถึง 2569 และวนลูป `page` แบบ Dynamic เหมือน Module 1

### 5.2 HTML Parsing Logic
ค้นหา `<div class="card">` ทั้งหมดในหน้าเว็บ และวนลูปดึงข้อมูลย่อยในแต่ละ Card:
1.  `edition`: หา `<div class="edition">` ดึง Text และใช้ `.strip()` ลบช่องว่าง
2.  `title`: หา `<div class="title">` ดึง Text และใช้ `.strip()`
3.  `researcher`: หา `<div class="researcher">` ดึง Text **ต้อง Clean ข้อมูล** โดย:
    *   ลบคำว่า `"โดย :"` ออก
    *   ลบการขึ้นบรรทัดใหม่ (`\n`, `\r`) และช่องว่างส่วนเกิน
    *   ผลลัพธ์ต้องเป็นชื่อที่คั่นด้วยลูกน้ำติดกัน เช่น `"นพ.กติกา อรรฆศิลป์, ภญ.ธมลวรรณ ดุลสัมพันธ์"`
    *   *Edge Case:* หากไม่พบข้อมูล ให้ใส่ `"N/A"`
4.  `download_url`: หา Tag `<a>` ที่มี Attribute `href` เริ่มต้นด้วย `/wp-json/doc/v1/dl` ใน Card นั้น (แปลงเป็น Absolute URL)

### 5.3 Output Schema (hitap_policy_brief.csv)
| Column Name | Data Type | Description | Example |
| :--- | :--- | :--- | :--- |
| `year` | Integer | ปี พ.ศ. (ได้จากตัวแปรใน Loop) | `2567` |
| `edition` | String | ลำดับฉบับที่ของ Policy Brief | `ฉบับที่ 213` |
| `title` | String | ชื่อหัวข้อ Policy Brief | `อนาคตการคัดกรองวัณโรคปอด...` |
| `researcher` | String | รายชื่อผู้วิจัย (Cleaned) | `นพ.กติกา อรรฆศิลป์, ภญ.ธมลวรรณ...` |
| `download_url` | String | ลิงก์ดาวน์โหลด (Absolute URL) | `https://www.hitap.net/wp-json/doc/...` |

### 5.4 Execution Flow (Module 2)
1. เตรียมไฟล์ CSV พร้อมเขียน Header
2. **[Loop ปี]** วนลูป `year` ตั้งแต่ 2555 ถึง 2569
3. **[Loop หน้า]** กำหนด `page = 1` และวนลูป:
    *   ยิง Request ไปที่ URL ของปีและหน้านั้น
    *   ค้นหา `<div class="card">` ทั้งหมด
    *   *Break Condition:* หากไม่พบ Card เลย ให้หยุด Loop หน้า (Break) เพื่อข้ามไปทำปีถัดไป
    *   หากพบ Card ให้วนลูปสกัดข้อมูลทีละ Card (`edition`, `title`, `researcher`, `download_url`)
    *   เขียนข้อมูลลง CSV (ดึงค่า `year` จาก Loop นอกมาใส่ด้วย)
    *   หน่วงเวลา 1-3 วินาที
    *   เพิ่มค่า `page += 1` แล้ววนซ้ำ Loop หน้า

---

### 👨‍💻 Note to Developer (ข้อความถึงทีม Dev)
1.  **Performance Warning (Module 1):** เนื่องจาก Module 1 มีการทำ 2-Level Scraping (ต้องยิง Request เข้าไปใน Detail URL ของทุก Card) โปรแกรมจะใช้เวลาทำงานค่อนข้างนาน ขอให้คงระบบ Rate Limiting (Sleep) ไว้อย่างเคร่งครัด เพื่อป้องกันไม่ให้ Server ปลายทาง Block IP ของเรา
2.  **Data Cleaning:** ในส่วนของ `<div class="researcher">` (Module 2) และ `<div class="researcher-name">` (Module 1) มี Whitespace และ Newline ใน HTML ค่อนข้างเยอะ ขอให้เขียน Logic หรือ Regex ในการ Clean ข้อมูลให้เรียบร้อยก่อนเขียนลง CSV
3.  **Logging:** ให้แสดง Log สถานะการทำงานบน Console ควบคู่กับการเขียนลงไฟล์ `scraping_error.log` เสมอ เพื่อให้ง่ายต่อการติดตามว่า Script ทำงานถึงปีไหน/หน้าไหนแล้ว

---