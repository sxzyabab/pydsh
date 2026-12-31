'''第一方命令在菜单上的中文面：分区名单与每条的标题、说明、拼写与图标。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..ui_基础界面组件 import 具名图标

__all__=['宿主命令面','添加分区','指令分区','宿主命令面录','分区行名','宿主面']


@数据类(frozen=True)
class 宿主命令面:
    '一条第一方命令的菜单面。图标缺席时这一行只放文字'
    名:str
    标签:str
    说明:str
    拼写:str
    图标:object|None


添加分区=('file','goal','plan','feedback')
指令分区=('compact','permission','model','export')

宿主命令面录={
    'goal':宿主命令面('goal','目标','设置或查看长期任务目标','目标',具名图标.目标16),
    'plan':宿主命令面('plan','计划','进入或退出计划模式','计划',具名图标.列表笔16),
    'feedback':宿主命令面('feedback','反馈','发送关于当前会话的反馈','反馈',None),
    'compact':宿主命令面('compact','压缩','压缩以上对话内容','压缩',None),
    'permission':宿主命令面(
        'permission','权限','切换权限预设（沙箱模式与审批策略）','权限',None),
    'export':宿主命令面('export','下载日志','将当前会话内容导出为 ZIP','导出',具名图标.下载16),
}

分区行名={'add':添加分区,'commands':指令分区}#服务按 add/commands 取分区名单
宿主面={}
for 名,面 in 宿主命令面录.items():
    宿主面[名]={
        'label':面.标签,
        'description':面.说明,
        'icon':面.图标,
        'token':面.拼写,
    }
