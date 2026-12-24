#mô phỏng lò phản ứng hạt nhân
Xin chào, đây là dự án đầu tiên của tôi

1. Hướng dẫn cách chơi & Quy trình vận hành chuẩn (600 MW)

Dựa trên logic vật lý và hệ thống chấm điểm của phiên bản này, bạn cần tuân thủ đúng trình tự 5 bước sau để tránh mất uy tín, tăng chỉ số Liability hoặc gây nổ vùng hoạt:

Bước 1: Khởi động hệ thống phụ trợ & Làm mát (Checklist #1, #2, #3)

1. Bật làm mát thanh điều khiển (CPS): Bấm bật CPS trước khi rút bất kỳ thanh điều khiển nào. Nếu quên, nhiệt độ CPS vượt 100°C sẽ làm kẹt toàn bộ thanh điều khiển (RODS JAMMED).
2. Bật tuần hoàn sơ cấp (MCP): Bật tối thiểu 2 bơm MCP (ví dụ MCP-1 và MCP-3 cho 2 vòng A/B) để tạo lưu lượng nước làm mát vùng hoạt trước khi tăng công suất.
3. Bật hệ thống thứ cấp (Secondary): Bật lần lượt CWP (bơm tuần hoàn bình ngưng), Tháp (tháp giải nhiệt), Bơm ngưng và ít nhất 1 bơm cấp MFP-A hoặc MFP-B để duy trì mức nước trống hơi (Drum A/B) quanh 55%.

Bước 2: Kéo lò tới hạn & Tăng công suất (Checklist #4)

1. Rút thanh thủ công (Thanh thủ công / phím ↑): Rút từ từ theo từng nấc +8 cm.
2. Kiểm soát độ phản ứng (Reactivity ρ): Giữ trị tuyệt đối |ρ| < 350 pcm. Tuyệt đối không để ρ vọt lên quá cao (gần mức tới hạn tức thời β = 650 pcm), vì công suất sẽ tăng theo hàm mũ và làm tan chảy vùng hoạt ngay lập tức.
3. Bật điều khiển tự động (AR / phím Space): Khi nhiệt công suất (Pth) đạt khoảng 180–200 MW, bật AR: ON để lò tự giữ mức công suất.

Bước 3: Chạy Tuabin & Hòa lưới điện (Checklist #5)

1. Mở van hơi (Van hơi / phím →): Khi áp suất (P) đạt trên 1.2 MPa, mở từ từ van hơi để đẩy tốc độ tuabin (Turbine RPM) lên ngưỡng định mức 3000 RPM.
2. Kích từ & Đồng bộ pha:
	• Khi RPM > 2750, bật Kích từ (Exc).
	• Quan sát góc lệch pha (Góc lệch ở tab Điện): đợi khi góc lệch nằm trong khoảng -12° đến +12° thì bấm Hòa lưới (Main). Hòa lưới khi lệch pha lớn sẽ làm hỏng trục tuabin.
	• Bật UAT (máy biến áp tự dùng) để lò tự cấp điện 6kV cho chính nó.

Bước 4: Xử lý sự cố đặc thù

• Hố Xenon (Xe sâu / 26/04 FULL): Khi Xenon ở mức 88–95%, lò bị "ngộ độc" phản ứng âm nặng. Chỉ rút thanh từ từ hoặc bơm giảm Boron (-60ppm B), không rút ồ ạt vì khi Xenon cháy hết, độ phản ứng dương sẽ bùng phát mất kiểm soát.
• Hiệu ứng đầu thanh than chì (AZ-5 SCRAM / phím F5): Trong v9.0, bấm AZ-5 sẽ gây ra một xung độ phản ứng dương (+1100 pcm) trong 1.7 giây đầu tiên. Nếu lò đang có hệ số rỗng hơi (Void) cao mà bấm AZ-5, xung này sẽ kích nổ lò ngay lập tức.
• Mất điện toàn trạm (SBO) & Mất nước làm mát (LOCA-3): Lập tức khởi động EDG-1 / EDG-2 (mất ~7–9 giây để sẵn sàng), giữ Nạp DC để không tụt áp dưới 175V (mất điều khiển), kích hoạt ECCS bơm nước khẩn cấp và bật H₂ Recombiner nếu khí Hydro vượt 50%.
-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Để mở và chạy các file mã nguồn Python (.py), HTML (.html), C++ (.cpp) và Java (.java) trên máy tính, bạn có thể làm theo hướng dẫn từng bước dưới đây:

1. Mở file HTML (.html)

File HTML là trang web
• Cách chạy: Nhấp đúp chuột trực tiếp vào file .html (hoặc chuột phải -> Open with -> chọn Google Chrome, Microsoft Edge, hoặc Cốc Cốc).
• Cách xem/sửa code: Chuột phải vào file -> Open with -> Notepad (hoặc VS Code).

2. Mở và chạy file Python (.py)

1. Cài đặt: Tải và cài đặt Python từ trang chủ Python.org. (Lưu ý: Khi cài trên Windows, nhớ tick vào ô "Add python.exe to PATH" ở màn hình đầu tiên).
2. Cách chạy:
	• Cách 1 (Nhanh): Nhấp đúp chuột vào file .py
	• Cách 2 (Qua Terminal/CMD): Mở thư mục chứa file, gõ cmd lên thanh địa chỉ rồi nhấn Enter, sau đó gõ lệnh:
python ten_file.py

3. Mở và chạy file C++ (.cpp)

Ngôn ngữ C++ cần biên dịch ra file chạy (.exe trên Windows) trước khi mở.
1. Cài đặt công cụ:
	• Cách đơn giản cho người mới: Tải phần mềm Dev-C++ hoặc Code::Blocks (đã tích hợp sẵn trình biên dịch). Mở file .cpp bằng phần mềm này rồi nhấn phím F11 (Compile & Run).
	• Cách chuyên nghiệp (VS Code + MinGW): Cài trình biên dịch g++ (MinGW), mở Terminal tại thư mục chứa file và gõ 2 lệnh:
g++ -std=c++17 ten_file.cpp -o chuong_trinh
./chuong_trinh

4. Mở và chạy file Java (.java)

1. Cài đặt: Tải và cài đặt JDK (Java Development Kit) từ trang chủ Oracle hoặc Adoptium.
2. Cách chạy: Mở Terminal/CMD tại thư mục chứa file .java (lưu ý tên file phải trùng khớp với tên public class bên trong code) và gõ lần lượt 2 lệnh:
javac TenFile.java
java TenFile
(Lệnh đầu tiên dịch code sang .class, lệnh thứ hai mở cửa sổ chương trình).

_Mẹo dùng chung cho cả 4 loại file_

Nếu bạn muốn một phần mềm duy nhất để mở, xem, chỉnh sửa và bấm nút chạy (Run) cho cả 4 loại file trên, hãy tải Visual Studio Code (VS Code) và cài thêm 2 tiện ích mở rộng (Extensions) bên trong nó là Python, C/C++, và Extension Pack for Java.
