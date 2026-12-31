'changes-review 右侧边栏标签种：一轮改动文件的逐文件对比'
from __future__ import annotations
lazy from .改动 import 解析改动审阅地址

__all__=['改动审阅种','改动审阅标识','登记改动审阅页签']

改动审阅种='changes-review'
改动审阅标识='@deepseek-ai/dsh-client-ui-deliverables'


def 登记改动审阅页签(标签表:object)->object:
    '把一轮改动文件的逐文件对比页签登记进标签表。标题用中文表里的第几轮'

    def 能打开(地址:object)->bool:
        '只有本包签发的审阅地址能开'
        坐标=解析改动审阅地址(地址)
        return 坐标 is not None

    def 标题(地址:object)->str:
        '标签标题。回合号来自地址'
        坐标=解析改动审阅地址(地址)
        if 坐标 is None:
            return 地址
        return '第 '+str(坐标.回合号)+' 轮改动'

    return 标签表.登记(
        改动审阅标识,
        改动审阅种,
        标题,
        模式表=('dsh-resource://changes-review/**',),
        可打开=能打开,
    )
