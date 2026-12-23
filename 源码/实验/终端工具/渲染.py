'持久终端工具结果的模型与 UI 渲染'
from __future__ import annotations
from ...工具.输出保留 import 文本保留器
from ...基础设施.通用工具 import utf8字节数

截断标记='\n[output truncated]'

def 保留文本(文本:str,最大字节:int,种类:str)->str:
    '按 head 或 tail 策略压进字节上限'
    if 种类=='head':
        保留器=文本保留器(前缀字节=最大字节)
    elif 种类=='tail':
        保留器=文本保留器(后缀字节=最大字节)
    else:
        raise ValueError('未知的保留种类：'+repr(种类))
    保留器 << 文本
    return 保留器.收尾().文本

def 后缀适配(正文:str,后缀:str,最大字节:int)->str:
    '正文加后缀并封顶'
    固定字节=utf8字节数(后缀)
    if 固定字节>=最大字节:
        return 保留文本(后缀,最大字节,'tail')
    return 保留文本(正文,最大字节-固定字节,'tail')+后缀

def 前缀适配(前缀:str,正文:str,最大字节:int)->str:
    '前缀加正文并封顶'
    固定=前缀+截断标记
    固定字节=utf8字节数(固定)
    if 固定字节>=最大字节:
        return 保留文本(固定,最大字节,'head')
    return 前缀+保留文本(正文,最大字节-固定字节,'tail')+截断标记

def 正文加后缀封顶(正文:str,元数据:str,上游截断:bool,最大字节:int)->str:
    '正文加元数据并封顶'
    后缀=元数据+(截断标记 if 上游截断 else '')
    完整=正文+后缀
    if utf8字节数(完整)<=最大字节:
        return 完整
    return 后缀适配(正文,元数据+截断标记,最大字节)

def 封顶终端文本(文本:str,最大字节:int)->str:
    '封顶一份完整终端确认，同时保住 UTF-8 切点'
    if utf8字节数(文本)<=最大字节:
        return 文本
    标记字节=utf8字节数(截断标记)
    if 标记字节>=最大字节:
        return 保留文本(截断标记,最大字节,'tail')
    return 保留文本(文本,最大字节-标记字节,'head')+截断标记

def 渲染打开(结果:dict,最大字节:int)->str:
    '渲染一次已创建会话及其有界 MOTD，返回面向模型的会话确认'
    显示名=结果['name'] if 'name' in 结果 else None
    会话号=结果['sessionId']
    标签=会话号 if 显示名 is None else str(会话号)+' ('+str(显示名)+')'
    前缀='started terminal session '+str(标签)+' [type: '+str(结果['type'])+']\n'
    开机原文=结果['motd'] if 'motd' in 结果 else None
    开机=开机原文 if 开机原文 is not None and len(开机原文)>0 else '(no startup output)'
    完整=前缀+开机
    if utf8字节数(完整)<=最大字节:
        return 完整
    return 前缀适配(前缀,开机,最大字节)

def 渲染发送(结果:dict,最大字节:int)->str:
    '渲染一次已结算的交互发送：终端输出加上等待/会话标记'
    视口原文=结果['viewport'] if 'viewport' in 结果 else None
    视口=视口原文 if 视口原文 is not None and len(视口原文)>0 else '(no new output)'
    会话状态=结果['sessionStatus']
    if 会话状态['kind']=='running':
        状态='running'
    else:
        退出码=会话状态['exitCode'] if 'exitCode' in 会话状态 else None
        信号=会话状态['signal'] if 'signal' in 会话状态 else None
        状态=('exited code='+str(退出码 if 退出码 is not None else 'null')
            +' signal='+str(信号 if 信号 is not None else 'null'))
    return 正文加后缀封顶(
        视口,
        '\n[wait: '+str(结果['waitReason'])+']\n[session: '+状态+']',
        结果['truncated'] is True,
        最大字节,
    )

def 渲染发送读取(读取:object)->str:
    """渲染一次增量后台操作读取：增量加上其上游截断标记。
    通用任务控制在加上任务状态后应用生产者的完整结果上限
    """
    增量=读取.增量 if 读取.增量 is not None else ''
    if 增量.endswith('\n') or len(增量)==0:
        分隔=''
    else:
        分隔='\n'
    if 读取.已截断 is True:
        return 增量+分隔+'[output truncated]'
    return 增量

def 渲染读取(结果:dict,最大字节:int)->str:
    '渲染一页有界历史：页文本加上分页与截断标记'
    页原文=结果['text'] if 'text' in 结果 else None
    页文本=页原文 if 页原文 is not None and len(页原文)>0 else '(no retained output)'
    return 正文加后缀封顶(
        页文本,
        '\n[lines: '+str(结果['lineBegin'])+'-'+str(结果['lineEnd'])+' of '+str(结果['totalLines'])+']',
        结果['truncated'] is True,
        最大字节,
    )

def 渲染列表(会话列表:list|None,最大字节:int)->str:
    '渲染所有者可见的活会话：每会话一行，或空标记'
    if 会话列表 is None or len(会话列表)==0:
        return '(no terminal sessions)'
    会话行列表=[]
    for 会话 in 会话列表:
        显示名=会话['name'] if 'name' in 会话 else None
        名段='' if 显示名 is None else ' ('+str(显示名)+')'
        进程号=会话['pid'] if 'pid' in 会话 else None
        进程段='' if 进程号 is None else ' pid='+str(进程号)
        会话状态=会话['status']
        if 会话状态['kind']=='running':
            状态='running'
        else:
            退出码=会话状态['exitCode'] if 'exitCode' in 会话状态 else None
            信号=会话状态['signal'] if 'signal' in 会话状态 else None
            状态=('exited code='+str(退出码 if 退出码 is not None else 'null')
                +' signal='+str(信号 if 信号 is not None else 'null'))
        会话行列表.append(str(会话['sessionId'])+名段+' ['+str(会话['type'])+'] '+状态+进程段)
    文本='\n'.join(会话行列表)
    return 正文加后缀封顶(文本,'',False,最大字节)
