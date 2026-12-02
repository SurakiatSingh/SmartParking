SMART PARKING 6 - Proteus + Arduino UNO + Python GUI + Mobile Web
=================================================================

โครงสร้างไฟล์
- SmartParking6.ino : โค้ด Arduino
- app.py             : Desktop GUI (Tkinter) + เว็บมือถือ (Flask)
- requirements.txt   : Python packages

1) วงจรใน Proteus
------------------
ใช้ Arduino UNO R3 และสวิตช์ SPST 6 ตัว (หรือ LogicState 6 ตัว) เพื่อจำลองเซนเซอร์

การต่อสวิตช์แบบแนะนำ (ใช้ INPUT_PULLUP):
- D2 ---- สวิตช์ P1 ---- GND
- D3 ---- สวิตช์ P2 ---- GND
- D4 ---- สวิตช์ P3 ---- GND
- D5 ---- สวิตช์ P4 ---- GND
- D6 ---- สวิตช์ P5 ---- GND
- D7 ---- สวิตช์ P6 ---- GND
- GND ของ Arduino ต่อกับกราวด์ร่วม

ความหมาย:
- สวิตช์ปิด/ON ต่อขาเข้ากับ GND = มีรถ (Occupied)
- สวิตช์เปิด/OFF = ไม่มีรถ (Free)

เพราะเปิด INPUT_PULLUP ใน Arduino จึงไม่ต้องใส่ตัวต้านทาน pull-up ภายนอก
ถ้าใช้ LogicState ให้ตรวจว่าระดับที่ส่งเข้าขาเป็น HIGH เมื่อว่าง และ LOW เมื่อมีรถ
ห้ามต่อ 5V ตรงกับ GND ผ่านสวิตช์โดยไม่มีโหลด/ข้อจำกัดที่เหมาะสม

2) โหลดโค้ดลง Arduino ใน Proteus
--------------------------------
1. เปิด Arduino IDE แล้วเปิด SmartParking6.ino
2. เลือก Board: Arduino Uno
3. ใช้ Sketch > Export Compiled Binary (หรือ Verify แล้วหาไฟล์ .hex ในโฟลเดอร์ build)
4. ใน Proteus ดับเบิลคลิก Arduino UNO
5. ใส่ path ของไฟล์ .hex ในช่อง Program File
6. ตั้ง Clock Frequency เป็น 16 MHz ถ้ามีช่องนี้
7. ตั้ง Serial baud rate เป็น 9600 ตามโค้ด
8. Run simulation แล้วสลับสวิตช์ P1-P6

3) สำคัญ: ต่อ Serial จาก Proteus ไป Python
------------------------------------------
Python ใช้ pyserial อ่านพอร์ต COM ของ Windows ส่วน UART ของ Arduino ใน Proteus
ไม่สามารถส่งข้อมูลเข้าพอร์ต COM จริงของคอมพิวเตอร์โดยอัตโนมัติได้ในทุกการติดตั้ง

วิธีเชื่อมต่อที่ใช้ได้:
A. หาก Proteus/เครื่องมือที่ใช้มี COMPIM และมี virtual COM port pair:
   - สร้างคู่พอร์ตเสมือน เช่น COM1 <-> COM2 ด้วย virtual serial port software
   - ต่อ Arduino TX (D1) ไป RXD ของ COMPIM
   - ต่อ GND ร่วม และกำหนด COMPIM เป็น COM1, 9600 baud
   - ตั้ง Python ให้เปิด COM2
   - การตั้งค่าขึ้นกับเวอร์ชัน Proteus และโปรแกรมสร้าง COM pair
B. หากไม่มี COMPIM/COM pair:
   - ทดสอบวงจรและ Serial output ด้วย Virtual Terminal ใน Proteus ก่อน
   - ต่อ Virtual Terminal RXD เข้ากับ Arduino TX (D1) และ GND ร่วม (ถ้าจำเป็น)
   - ใช้ Python กับ Arduino UNO จริงผ่าน USB เพื่อทดสอบ GUI และเว็บแยกจาก Proteus
อย่าเปิดพอร์ต COM เดียวกันใน Virtual Terminal และ Python พร้อมกัน

4) ติดตั้ง Python packages (Windows)
------------------------------------
เปิด CMD/PowerShell ในโฟลเดอร์นี้:
    py -m pip install -r requirements.txt

หาก py ไม่ทำงาน ให้ลอง:
    python -m pip install -r requirements.txt

5) รันโปรแกรม
-------------
    py app.py --port COM2

เปลี่ยน COM3 เป็นพอร์ตที่ถูกต้อง เช่น COM2
หน้าต่าง Desktop GUI จะเปิดขึ้น และเว็บเซิร์ฟเวอร์จะเริ่มที่ port 5000
กด Refresh Ports แล้วเลือกพอร์ต จากนั้นกด Connect / Restart

6) เปิดเว็บบนมือถือ
-------------------
1. ให้มือถือและคอมพิวเตอร์อยู่ใน Wi-Fi เครือข่ายเดียวกัน
2. ดู IPv4 ของคอมพิวเตอร์ด้วยคำสั่ง:
       ipconfig
   ดูบรรทัด IPv4 Address ของ Wi-Fi adapter เช่น 192.168.1.25
3. บนมือถือเปิด Chrome แล้วเข้า:
       http://192.168.1.25:5000
   แทน IP ตัวอย่างด้วย IP จริงของคอมพิวเตอร์
4. ถ้าเปิดไม่ได้ ให้ตรวจ Windows Firewall อนุญาต Python บน Private network
   และตรวจว่า Wi-Fi ไม่ใช่ Guest network / AP isolation
   อย่าเปิด port นี้สู่อินเทอร์เน็ตสาธารณะ

7) รูปแบบข้อมูล Serial
----------------------
Arduino ส่ง JSON ทีละบรรทัด เช่น:
    {"slots":[1,0,0,1,0,0]}

1 = มีรถ, 0 = ว่าง
Python จะอัปเดตสถานะเฉพาะเมื่อได้รับ JSON ที่มีครบ 6 ค่า

8) ทดสอบทีละขั้น
----------------
1. ทดสอบ Arduino ใน Proteus โดยสลับสวิตช์แต่ละช่อง
2. ตรวจ output ใน Virtual Terminal ว่าค่า 1/0 เปลี่ยนตรงกับสวิตช์
3. ติดตั้ง requirements แล้วรัน app.py
4. เชื่อม Serial ผ่าน COM pair หรือ Arduino จริง
5. ตรวจว่า Desktop GUI เปลี่ยนสีช่องว่างเป็นเขียว และช่องไม่ว่างเป็นแดง
6. เปิดเว็บมือถือผ่าน IP คอมพิวเตอร์และ port 5000
7. สลับสวิตช์อีกครั้งและดูว่าหน้าเว็บอัปเดตภายในประมาณ 1 วินาที

ข้อจำกัด:
- ตัวอย่างนี้ใช้สวิตช์แทนเซนเซอร์ เพื่อให้จำลองได้ง่าย
- เมื่อใช้ Proteus ต้องมีวิธี bridge Serial ไปยัง COM ที่ Python เปิดอ่านได้
- หากใช้ Arduino จริงต่อ USB ให้เลือก COM ของ Arduino ใน Device Manager
- ระบบนี้เป็นต้นแบบสำหรับการศึกษา ไม่ใช่ระบบควบคุมไม้กั้นหรือความปลอดภัยในลานจอดจริง


การตั้งค่าพอร์ตตามที่ร้องขอ:
- Proteus COMPIM = COM1
- Python app.py = COM2
- ต้องสร้าง Virtual Serial Port Pair ที่เชื่อม COM1 กับ COM2 จริงก่อนใช้งาน
- ตั้ง baud rate 9600, 8 data bits, no parity, 1 stop bit (9600 8N1)
- ต่อ Arduino D1/TX ไป COMPIM RXD
- Virtual Terminal ใช้ตรวจข้อความใน Proteus ได้ แต่ไม่ได้ส่งข้อมูลไป COM ของ Windows ด้วยตัวเอง
