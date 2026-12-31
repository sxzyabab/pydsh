from __future__ import annotations
lazy from ....基础设施.通用工具 import 获取内部数据,设置内部数据

__all__=[
    '相邻智能体发消息工具标记','投递子智能体提示键',
    '标记相邻智能体发消息工具','是相邻智能体发消息工具',
    '排队宿主子智能体提示','转向宿主子智能体提示',
]

相邻智能体发消息工具标记='dsh.subagent.adjacentAgentSendMessageTool'#进程稳定标记，不进入模型可见模式
投递子智能体提示键='dsh.subagent.deliverPrompt'#宿主投递键，不进入公开服务方法表

def 标记相邻智能体发消息工具(定义:object)->object:
    '给标准 send_message 定义装上内部身份，不改模型可见模式'
    设置内部数据(定义,相邻智能体发消息工具标记,True)
    return 定义

def 是相邻智能体发消息工具(定义:object)->bool:
    '可见定义是否带标准相邻消息工具身份'
    if 定义 is None:
        return False
    return 获取内部数据(定义,相邻智能体发消息工具标记,False) is True

def 排队宿主子智能体提示(运行时:object,父智能体:object,子标识:str,内容:object,来源:dict)->str:
    '把一条宿主协议消息排进后续回合，不另开服务操作'
    return 运行时.投递提示(父智能体,子标识,内容,来源,'queue')

def 转向宿主子智能体提示(运行时:object,父智能体:object,子标识:str,内容:object,来源:dict)->str:
    '把一条宿主协议消息转到最近一步，不另开服务操作'
    return 运行时.投递提示(父智能体,子标识,内容,来源,'steer')
