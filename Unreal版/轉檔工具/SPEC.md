# 南藝大嘉年華賽 Unreal 版（UE 5.8.4、C++ 專案 NanyiRace，裝置路徑 D:\UE5Projects\NanyiRace）
座標：UE 公分 X=webx*100, Y=webz*100, Z=weby*100（左手系）。FBX 沿用 ue/Tools/mesh.py 的 emit/export 做法（Blender y 反向、import_uniform_scale=100）。
車頭朝向：web heading h 滿足 前進=(sin h, cos h) (x,z) → UE yaw = atan2(cos h, sin h)。
地圖 /Game/Race/Maps/Race，關卡裡只有靜態場景+光（Python 建）。C++ GameMode ANRGameMode 設為全域預設，載入地圖後自行生出車、障礙物、HUD。
資產（Python 匯入，C++ 只用 LoadObject，缺了要能退回 /Engine/BasicShapes 不能崩）：
 /Game/Race/Car/SM_Car_Body（原點=車底中心地面高度 0，車頭 +X）、SM_Car_WheelF、SM_Car_WheelR（原點輪心，軸向 Y）；材質參數：槽名 CarPaint 的 MI 有向量參數 Color；尾燈槽名 CarBrake 有純量參數 Glow(0..1)
   輪子位置寫在 /home/claude/uer/work/car.json {wheels:[[x,y,z]*4 公分 FL,FR,RL,RR], radius}
 /Game/Race/Prop/SM_O_{crate,cone,tyre,bale,bar,ramp,pad,drum}：原點=底部中心，前進方向 +X；尺寸同網頁 obs.js（ramp 為單位尺寸 L=W=H=100cm，C++ 依 RAMP 的 L,W,H 縮放；drum 原點在圓心、軸向 Y、半徑 100cm）
 拱門、旗子、起終點門架、氣球、護欄、路面全部是靜態場景，不歸 C++。
 粒子：C++ 自己用 InstancedStaticMesh 做煙（/Game/Race/FX/SM_Puff + M_Puff，PerInstanceCustomData0=透明度 1=亮度）、胎痕（/Game/Race/FX/SM_Skid + M_Skid，custom0=濃度）、氮氣火焰 /Game/Race/FX/SM_Flame（長度朝 -X，原點在噴口）
高度：C++ 用 header 內嵌的賽道橫斷面高度表，不用射線。
命令列：-NRBot 自動駕駛；-NRShots 依里程把 1920x1080 截圖存到 Saved/NA/shots/（用 FScreenshotRequest）後離開；-NRDir=back；-NRPerf 寫 Saved/NA/perf.json（平均 fps、1% low）
