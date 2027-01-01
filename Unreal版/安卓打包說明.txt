把 Unreal 版做成安卓 APK

一、只要做一次
1. 打開 Epic Games Launcher，左邊 Unreal Engine，上面 Library（媒體庫）。
   找到 5.8，按 Launch 旁邊的小箭頭，選 Options（選項），勾 Android，按 Apply（套用）。
2. 點兩下 apk.bat，它會自己檢查並安裝安卓開發工具。
   如果跳出授權條款，要你自己看過再決定同不同意。

   自動裝不起來的話，手動裝：
   a. 裝 Android Studio，打開一次讓它下載 SDK。
   b. Settings - Languages & Frameworks - Android SDK - SDK Tools，
      勾 Android SDK Command-line Tools (latest)，按 Apply。
   c. 裝 JDK 21，把環境變數 JAVA_HOME 指到它。太新的 Java 會失敗。
   d. 跑 D:\UE5Projects\UE_5.8\Engine\Extras\Android\SetupAndroid.bat，然後重開機。

二、每次要出 APK
1. 先跑完 build.bat（校園要先匯入）。
2. 關掉 Unreal，點兩下 apk.bat，等到出現「完成」。
3. APK 在「成品」資料夾。

手機要 Android 8 以上、支援 Vulkan。
裡面的兩首配樂是別人的演奏錄音，這個 APK 自己玩就好，不要公開發布。
