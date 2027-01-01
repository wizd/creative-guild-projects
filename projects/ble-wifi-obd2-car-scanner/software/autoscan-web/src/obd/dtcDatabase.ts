/**
 * Bilingual (CN/EN) Automotive OBD-II DTC Encyclopedia (SAE J2012 P0xxx / C0xxx / B0xxx / U0xxx)
 */

export type DtcSeverity = 'critical' | 'warning' | 'info';

export interface DtcEntry {
  code: string;
  system: 'Powertrain' | 'Chassis' | 'Body' | 'Network';
  severity: DtcSeverity;
  titleZh: string;
  titleEn: string;
  causesZh: string;
  adviceZh: string;
}

export const DTC_DATABASE: readonly DtcEntry[] = [
  { code: 'P0100', system: 'Powertrain', severity: 'warning', titleZh: '空气流量传感器 (MAF) 电路故障', titleEn: 'Mass or Volume Air Flow Circuit Malfunction', causesZh: 'MAF 传感器脏污、插头松动或进气管漏气', adviceZh: '清洁空气流量计并检查进气道卡箍密封性' },
  { code: 'P0101', system: 'Powertrain', severity: 'warning', titleZh: '空气流量传感器范围/性能故障', titleEn: 'MAF Circuit Range/Performance Problem', causesZh: '空滤堵塞、进气真空漏气或 MAF 信号漂移', adviceZh: '更换脏污空滤，对比怠速 MAF 克/秒读数' },
  { code: 'P0106', system: 'Powertrain', severity: 'warning', titleZh: '进气歧管绝对压力 (MAP) 性能异常', titleEn: 'MAP/Barometric Pressure Circuit Range/Performance', causesZh: 'MAP 传感器积碳、真空管龟裂或节气门积碳', adviceZh: '熄火通电核对 MAP 是否接近当地大气压 (~101 kPa)' },
  { code: 'P0113', system: 'Powertrain', severity: 'info', titleZh: '进气温度传感器 (IAT) 信号电压过高', titleEn: 'Intake Air Temperature Sensor 1 Circuit High', causesZh: 'IAT 插头断路或线束对地开路', adviceZh: '检查空气滤清器箱上温度传感器插接件' },
  { code: 'P0115', system: 'Powertrain', severity: 'warning', titleZh: '发动机冷却液温度传感器 (ECT) 电路故障', titleEn: 'Engine Coolant Temperature Circuit Malfunction', causesZh: '水温传感器失效或线束接触不良', adviceZh: '冷车核对水温是否接近环境气温，异常则更换 ECT' },
  { code: 'P0118', system: 'Powertrain', severity: 'critical', titleZh: '冷却液温度传感器电路电压过高', titleEn: 'Engine Coolant Temperature Sensor 1 Circuit High', causesZh: '水温传感器开路、插头脱落或内部热敏电阻断路', adviceZh: '可能导致冷却风扇常转或冷启动困难，尽快检修 ECT 线束' },
  { code: 'P0121', system: 'Powertrain', severity: 'warning', titleZh: '节气门位置传感器 (TPS) 范围/性能故障', titleEn: 'Throttle/Pedal Position Sensor A Range/Performance', causesZh: '电子节气门积碳卡滞或位置传感器磨损', adviceZh: '清洗节气门并执行怠速自学习匹配' },
  { code: 'P0128', system: 'Powertrain', severity: 'warning', titleZh: '冷却液节温器温度低于调节值', titleEn: 'Coolant Thermostat Below Regulating Temperature', causesZh: '节温器常开卡滞或冷却液不足导致热车极慢', adviceZh: '检查暖机后水温是否低于 75°C，必要时更换节温器' },
  { code: 'P0130', system: 'Powertrain', severity: 'warning', titleZh: '前氧传感器 (Bank 1 Sensor 1) 电路故障', titleEn: 'O2 Sensor Circuit (Bank 1 Sensor 1)', causesZh: '前氧传感器老化、排气管前段漏气或线束烧蚀', adviceZh: '观察闭环状态下氧传感器信号波形及 STFT 燃油修正' },
  { code: 'P0135', system: 'Powertrain', severity: 'info', titleZh: '前氧传感器加热器电路故障', titleEn: 'O2 Sensor Heater Circuit (Bank 1 Sensor 1)', causesZh: '氧传感器内部加热丝断路或加热保险丝熔断', adviceZh: '测量氧传感器加热电阻，异常则更换氧传感器' },
  { code: 'P0171', system: 'Powertrain', severity: 'warning', titleZh: '燃油系统混合气过稀 (第 1 组)', titleEn: 'System Too Lean (Bank 1)', causesZh: '进气真空管漏气、PCV 阀损坏、油压偏低或 MAF 脏污', adviceZh: '重点排查进气歧管漏气并观察 STFT/LTFT 是否持续 > +10%' },
  { code: 'P0172', system: 'Powertrain', severity: 'warning', titleZh: '燃油系统混合气过浓 (第 1 组)', titleEn: 'System Too Rich (Bank 1)', causesZh: '喷油嘴滴漏、碳罐电磁阀常开、水温偏低或油压过高', adviceZh: '检查碳罐电磁阀密封性与喷油嘴雾化，观察 STFT 是否持续 < -10%' },
  { code: 'P0174', system: 'Powertrain', severity: 'warning', titleZh: '燃油系统混合气过稀 (第 2 组)', titleEn: 'System Too Lean (Bank 2)', causesZh: 'V 型发动机第 2 组进气漏气或喷油量不足', adviceZh: '若同时报 P0171+P0174 多为公共进气/油压问题' },
  { code: 'P0190', system: 'Powertrain', severity: 'critical', titleZh: '燃油油轨压力传感器电路故障', titleEn: 'Fuel Rail Pressure Sensor A Circuit', causesZh: '直喷油轨压力传感器损坏或高压油泵供油异常', adviceZh: '勿强行高速行驶，检查高压油轨压力数据流' },
  { code: 'P0201', system: 'Powertrain', severity: 'critical', titleZh: '第 1 缸喷油器电路开路', titleEn: 'Injector Circuit/Open - Cylinder 1', causesZh: '1 缸喷油嘴线圈断路、插头虚接或 ECU 驱动级故障', adviceZh: '测量 1 缸喷油嘴电阻并与相邻气缸交叉验证' },
  { code: 'P0217', system: 'Powertrain', severity: 'critical', titleZh: '发动机冷却液过热保护', titleEn: 'Engine Coolant Over Temperature Condition', causesZh: '冷却液泄漏、水泵失效、散热风扇不转或节温器卡闭', adviceZh: '立即安全靠边熄火降温！严禁高温时直接拧开水箱盖' },
  { code: 'P0234', system: 'Powertrain', severity: 'critical', titleZh: '涡轮增压器超压状态', titleEn: 'Turbocharger/Supercharger Overboost Condition', causesZh: '泄压阀卡滞、增压压力电磁阀故障或真空管脱落', adviceZh: '避免急加速，排查涡轮旁通阀与 MAP 压力峰值' },
  { code: 'P0299', system: 'Powertrain', severity: 'warning', titleZh: '涡轮增压器增压不足', titleEn: 'Turbocharger/Supercharger Underboost', causesZh: '中冷器管路漏气、泄压阀关闭不严或涡轮叶片磨损', adviceZh: '做进气加压烟雾测漏并检查增压管卡箍' },
  { code: 'P0300', system: 'Powertrain', severity: 'critical', titleZh: '检测到随机/多缸失火', titleEn: 'Random/Multiple Cylinder Misfire Detected', causesZh: '火花塞老化、点火线圈击穿、燃油品质差、进气漏气或缸压不足', adviceZh: '若故障灯闪烁请立即减速停车以防损坏三元催化器，优先检查火花塞与点火线圈' },
  { code: 'P0301', system: 'Powertrain', severity: 'critical', titleZh: '检测到第 1 缸失火', titleEn: 'Cylinder 1 Misfire Detected', causesZh: '1 缸火花塞积碳、点火线圈失效或喷油器堵塞', adviceZh: '将 1 缸与 2 缸点火线圈对调观察失火是否转移' },
  { code: 'P0302', system: 'Powertrain', severity: 'critical', titleZh: '检测到第 2 缸失火', titleEn: 'Cylinder 2 Misfire Detected', causesZh: '2 缸火花塞间隙过大、点火线圈故障或缸内积碳', adviceZh: '拆检 2 缸火花塞电极颜色并对调点火线圈排查' },
  { code: 'P0303', system: 'Powertrain', severity: 'critical', titleZh: '检测到第 3 缸失火', titleEn: 'Cylinder 3 Misfire Detected', causesZh: '3 缸点火系统异常或喷油嘴雾化不良', adviceZh: '检查 3 缸火花塞、点火线圈与喷油嘴电阻' },
  { code: 'P0304', system: 'Powertrain', severity: 'critical', titleZh: '检测到第 4 缸失火', titleEn: 'Cylinder 4 Misfire Detected', causesZh: '4 缸火花塞或点火线圈老化', adviceZh: '对调 4 缸点火线圈并检查高压帽绝缘裂纹' },
  { code: 'P0325', system: 'Powertrain', severity: 'warning', titleZh: '爆震传感器 1 电路故障', titleEn: 'Knock Sensor 1 Circuit (Bank 1)', causesZh: '爆震传感器线束老鼠咬断、传感器开裂或扭矩不当', adviceZh: '按标准油号加油并检查发动机缸体爆震传感器插头' },
  { code: 'P0335', system: 'Powertrain', severity: 'critical', titleZh: '曲轴位置传感器 A 电路故障', titleEn: 'Crankshaft Position Sensor A Circuit', causesZh: '曲轴位置传感器失效、信号盘铁屑污染或线束破损', adviceZh: '可能导致无法启动或行驶熄火，需尽快更换 CKP 传感器' },
  { code: 'P0340', system: 'Powertrain', severity: 'critical', titleZh: '凸轮轴位置传感器 A 电路故障', titleEn: 'Camshaft Position Sensor A Circuit (Bank 1)', causesZh: '凸轮轴传感器故障、正时链条拉长或 VVT 机油脏污', adviceZh: '检查凸轮轴传感器信号及正时相位偏差' },
  { code: 'P0401', system: 'Powertrain', severity: 'warning', titleZh: '废气再循环 (EGR) 流量不足', titleEn: 'Exhaust Gas Recirculation Flow Insufficient', causesZh: 'EGR 阀积碳卡滞或 EGR 通道堵塞', adviceZh: '拆洗 EGR 阀与歧管积碳，验证电磁阀动作' },
  { code: 'P0420', system: 'Powertrain', severity: 'warning', titleZh: '三元催化器转换效率低于阈值 (第 1 组)', titleEn: 'Catalyst System Efficiency Below Threshold (Bank 1)', causesZh: '三元催化器老化中毒、排气管漏气或后氧传感器误报', adviceZh: '先排除失火和排气管漏气，再比对前后氧传感器电压波形' },
  { code: 'P0430', system: 'Powertrain', severity: 'warning', titleZh: '三元催化器转换效率低于阈值 (第 2 组)', titleEn: 'Catalyst System Efficiency Below Threshold (Bank 2)', causesZh: '第 2 组三元催化效率下降或后氧传感器老化', adviceZh: '检查 Bank 2 排气密封及氧传感器反馈' },
  { code: 'P0440', system: 'Powertrain', severity: 'info', titleZh: '燃油蒸发排放系统 (EVAP) 故障', titleEn: 'Evaporative Emission Control System Malfunction', causesZh: '油箱盖未拧紧、密封圈老化或碳罐管路漏气', adviceZh: '优先重新拧紧油箱盖并检查碳罐电磁阀' },
  { code: 'P0442', system: 'Powertrain', severity: 'info', titleZh: 'EVAP 燃油蒸发系统检测到微小泄漏', titleEn: 'EVAP System Leak Detected (Small Leak)', causesZh: '油箱盖密封垫干裂或碳罐软管微裂纹', adviceZh: '检查油箱盖胶圈，必要时做 EVAP 烟雾测漏' },
  { code: 'P0455', system: 'Powertrain', severity: 'warning', titleZh: 'EVAP 燃油蒸发系统检测到大量泄漏', titleEn: 'EVAP System Leak Detected (Gross Leak)', causesZh: '油箱盖未盖好、碳罐电磁阀常开或通风管脱落', adviceZh: '检查油箱盖与碳罐电磁阀真空管路' },
  { code: 'P0500', system: 'Powertrain', severity: 'warning', titleZh: '车速传感器 (VSS) A 故障', titleEn: 'Vehicle Speed Sensor A Malfunction', causesZh: '轮速传感器/变速箱输出轴传感器异常或 ABS 模块通信中断', adviceZh: '比对仪表车速与 OBD2 010D 车速数据是否归零' },
  { code: 'P0505', system: 'Powertrain', severity: 'warning', titleZh: '怠速控制系统故障', titleEn: 'Idle Air Control System Malfunction', causesZh: '节气门脏污、怠速马达卡滞或进气漏气', adviceZh: '清洗节气门体并检查真空管' },
  { code: 'P0507', system: 'Powertrain', severity: 'info', titleZh: '怠速控制系统转速高于预期', titleEn: 'Idle Air Control System RPM Higher Than Expected', causesZh: '节气门后方真空漏气或清洗后未做怠速匹配', adviceZh: '排查 PCV/刹车助力真空管并重置节气门自学习' },
  { code: 'P0562', system: 'Powertrain', severity: 'critical', titleZh: '系统供电电压过低', titleEn: 'System Voltage Low', causesZh: '12V 蓄电池亏电老化、发电机不发电或皮带打滑', adviceZh: '怠速检测电池电压：若低于 13.2V 请重点检查发电机与电瓶桩头' },
  { code: 'P0563', system: 'Powertrain', severity: 'critical', titleZh: '系统供电电压过高', titleEn: 'System Voltage High', causesZh: '发电机电压调节器失效导致过充 (>15.5V)', adviceZh: '存在损坏车机与 ECU 风险，避免继续行驶并检修发电机调节器' },
  { code: 'P0606', system: 'Powertrain', severity: 'critical', titleZh: 'ECU/PCM 主处理器故障', titleEn: 'ECM/PCM Processor Fault', causesZh: 'ECU 供电接地不良、固件异常或内部硬件故障', adviceZh: '先核查蓄电池供电与发动机搭铁线，再做专业诊断' },
  { code: 'P0700', system: 'Powertrain', severity: 'critical', titleZh: '变速箱控制系统 (TCM) 请求点亮故障灯', titleEn: 'Transmission Control System (MIL Request)', causesZh: '自动变速箱控制模块记录了具体换挡/电磁阀/油压故障', adviceZh: '此为汇总提示码，请进一步读取 TCM 具体 P07xx 故障码' },
  { code: 'P0715', system: 'Powertrain', severity: 'warning', titleZh: '变速箱输入/涡轮转速传感器电路故障', titleEn: 'Input/Turbine Speed Sensor A Circuit', causesZh: '变速箱转速传感器沾附铁屑或内部线圈断路', adviceZh: '检查变速箱油质并测量输入轴传感器信号' },
  { code: 'P0730', system: 'Powertrain', severity: 'critical', titleZh: '变速箱传动比不正确', titleEn: 'Incorrect Gear Ratio', causesZh: '变速箱油液严重不足、阀体油压低或离合器片打滑', adviceZh: '立即检查 ATF 变速箱油液位与油质，勿暴力驾驶' },
  { code: 'P0741', system: 'Powertrain', severity: 'warning', titleZh: '液力变矩器锁止离合器卡在关闭/无锁止', titleEn: 'Torque Converter Clutch Circuit Performance/Stuck Off', causesZh: '锁止电磁阀脏污卡滞或 ATF 油老化', adviceZh: '检查高速巡航滑差转速并更换变速箱油/检修电磁阀' },
  { code: 'P2096', system: 'Powertrain', severity: 'warning', titleZh: '三元催化器后燃油修正过稀 (第 1 组)', titleEn: 'Post Catalyst Fuel Trim System Too Lean (Bank 1)', causesZh: '三元催化前段排气微漏或后氧传感器偏差', adviceZh: '检查排气接口垫片是否漏气' },
  { code: 'P2135', system: 'Powertrain', severity: 'critical', titleZh: '电子节气门位置传感器 A/B 电压相关性故障', titleEn: 'Throttle/Pedal Position Sensor A/B Voltage Correlation', causesZh: '电子节气门双通道电位计磨损或插头接触不良', adviceZh: '车辆可能进入限速跛行模式，优先检查节气门插头及总成' },
  { code: 'P2187', system: 'Powertrain', severity: 'warning', titleZh: '怠速时混合气过稀 (第 1 组)', titleEn: 'System Too Lean at Idle (Bank 1)', causesZh: '曲轴箱通风阀 (PCV) 破损或怠速小真空管漏气', adviceZh: '拔开油尺/机油盖听吸气声判断 PCV 膜片是否破裂' },
  { code: 'C0035', system: 'Chassis', severity: 'warning', titleZh: '左前轮速传感器电路故障 (ABS/ESP)', titleEn: 'Left Front Wheel Speed Sensor Circuit', causesZh: '左前 ABS 轮速传感器脏污、线束磨破或磁环损坏', adviceZh: 'ABS/ESP 可能暂时禁用，常规制动仍有效但请尽快检查轮速线束' },
  { code: 'C0040', system: 'Chassis', severity: 'warning', titleZh: '右前轮速传感器电路故障 (ABS/ESP)', titleEn: 'Right Front Wheel Speed Sensor Circuit', causesZh: '右前轮速传感器断路或轴承磁编码器受损', adviceZh: '检查右前轮毂内侧传感器插头与线束' },
  { code: 'C0050', system: 'Chassis', severity: 'warning', titleZh: '右后轮速传感器电路故障 (ABS/ESP)', titleEn: 'Right Rear Wheel Speed Sensor Circuit', causesZh: '右后轮速传感器信号中断或进水氧化', adviceZh: '清理传感器探头并测试线束导通' },
  { code: 'B0100', system: 'Body', severity: 'critical', titleZh: '前部电子碰撞传感器故障 (SRS 安全气囊)', titleEn: 'Electronic Frontal Sensor 1 Malfunction', causesZh: '前碰撞传感器插头氧化、线束受损或气囊模块异常', adviceZh: '涉及安全气囊系统，严禁带电拔插黄色气囊插头，需专业维修' },
  { code: 'U0001', system: 'Network', severity: 'critical', titleZh: '高速 CAN 通信总线故障', titleEn: 'High Speed CAN Communication Bus', causesZh: 'CAN_H/CAN_L 短路、进水氧化或终端电阻异常 (正常约 60Ω)', adviceZh: '熄火断电测量 OBD 6脚与14脚电阻是否约为 60Ω' },
  { code: 'U0100', system: 'Network', severity: 'critical', titleZh: '与发动机控制模块 (ECM/PCM) 失去 CAN 通信', titleEn: 'Lost Communication With ECM/PCM A', causesZh: 'ECM 供电/搭铁故障、CAN 总线断路或蓄电池亏电', adviceZh: '检查主继电器、电瓶电压及 OBD CAN 总线波形' },
  { code: 'U0101', system: 'Network', severity: 'warning', titleZh: '与变速箱控制模块 (TCM) 失去 CAN 通信', titleEn: 'Lost Communication With TCM', causesZh: 'TCM 保险丝熔断、插头进水或 CAN 分支断线', adviceZh: '检查变速箱模块供电保险与线束插头' },
  { code: 'U0121', system: 'Network', severity: 'warning', titleZh: '与防抱死制动模块 (ABS) 失去通信', titleEn: 'Lost Communication With Anti-Lock Brake System (ABS) Module', causesZh: 'ABS 泵供电异常或 CAN 通信中断', adviceZh: '检查机舱保险盒内 ABS 供电保险与插头锁扣' },
  { code: 'U0140', system: 'Network', severity: 'info', titleZh: '与车身控制模块 (BCM) 失去通信', titleEn: 'Lost Communication With Body Control Module', causesZh: '低电压瞬断或 BCM CAN 休眠唤醒异常', adviceZh: '检查蓄电池健康度并观察是否反复出现' },
];

const DTC_MAP = new Map<string, DtcEntry>(DTC_DATABASE.map((e) => [e.code, e]));

export function lookupDtc(code: string): DtcEntry {
  const norm = code.trim().toUpperCase();
  const found = DTC_MAP.get(norm);
  if (found) return found;

  const prefix = norm[0] ?? 'P';
  const systemMap: Record<string, DtcEntry['system']> = {
    P: 'Powertrain',
    C: 'Chassis',
    B: 'Body',
    U: 'Network',
  };
  return {
    code: norm,
    system: systemMap[prefix] ?? 'Powertrain',
    severity: 'warning',
    titleZh: `厂商扩展诊断故障码 (${norm})`,
    titleEn: `Manufacturer-Specific Diagnostic Trouble Code (${norm})`,
    causesZh: '该代码为特定车企扩展码，请结合冻结帧数据与车型维修手册排查',
    adviceZh: '建议记录出现时的车速/水温/转速工况，再对照对应品牌维修手册处理',
  };
}
