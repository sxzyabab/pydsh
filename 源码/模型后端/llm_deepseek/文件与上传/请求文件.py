'共享 Files 解析、有界陈旧 id 恢复与归一化图诊断'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.超时 import 到点句柄,超时取值工具
lazy from ..异常 import 文件解析失败
if 仅类型检查:
    from ....附件.附件 import 请求图像附件
    from ..配置与入口.配置 import 文件政策
    from .文件仓 import 深求文件仓
    from .文件接口 import 文件连接

__all__=['文件解析失败','请求文件','图片位置','用过的出现','请求文件诊断']

@数据类(frozen=True)
class 图片位置:
    '请求里一张图的消息序号与图片序号'
    消息:int
    图片:int

@数据类(frozen=True)
class 用过的出现:
    '一次请求里已经解析过的文件出现'
    版本:object
    文件标识:object
    位置:图片位置

类名前=re.compile(r'(?:unsupported|invalid|cannot read|failed to (?:decode|process)).{0,40}image',re.I)
图前=re.compile(r'image.{0,40}(?:unsupported|invalid|cannot be decoded)',re.I)
文件词=re.compile(r'\bfile(?:[_ -]?(?:id|api|not[_ -]?found|deleted|expired))?',re.I)
缺失=re.compile(r'(?:expired|not[_ -]?found|deleted|do(?:es)? not exist|not created under (?:this|your) account)',re.I)
非法号=re.compile(r'(?:invalid.{0,20}file[_ -]?(?:id|api)|file[_ -]?(?:id|api).{0,20}invalid)',re.I)

class 请求文件诊断:
    '提供方详情到文件失败归因的纯判定'
    @staticmethod
    def 拒归一化图(详情:str)->bool:
        '详情是否像拒归一化图'
        return 类名前.search(详情) is not None or 图前.search(详情) is not None

    @staticmethod
    def 拒文件号(详情:str)->bool:
        '详情是否像拒文件 id'
        return 文件词.search(详情) is not None and (缺失.search(详情) is not None or 非法号.search(详情) is not None)

    @staticmethod
    def 点名文件号(详情:str,文件号:str)->bool:
        '详情是否独立点名该 id'
        起点=详情.find(文件号)
        while 起点>=0:
            前邻=详情[起点-1] if 起点>0 else None
            后邻=详情[起点+len(文件号)] if 起点+len(文件号)<len(详情) else None
            前界=前邻 is None or not (前邻.isalnum() or 前邻 in '_-')
            后界=后邻 is None or not (后邻.isalnum() or 后邻 in '_-')
            if 前界 and 后界:
                return True
            起点=详情.find(文件号,起点+1)
        return False

    @classmethod
    def 陈旧映射(类,文件列表:list,详情:str)->list:
        '选出该作废的映射'
        去重={}
        for 文件项 in 文件列表:
            去重[文件项.版本.变体标识+'\0'+文件项.文件标识]=文件项
        唯一=list(去重.values())
        精确=[文件项 for 文件项 in 唯一 if 类.点名文件号(详情,文件项.文件标识)]
        return 精确 if len(精确)>0 else 唯一

    @staticmethod
    def 事实串(文件项:用过的出现)->str:
        '诊断用事实串'
        版本=文件项.版本
        附件名=版本.附件.名称 or 版本.附件.附件标识
        色彩='sRGBA' if 版本.有alpha else 'sRGB'
        return '"'+str(附件名)+'" 位于消息 '+str(文件项.位置.消息)+'，图片 '+str(文件项.位置.图片)+'（'+str(版本.媒体类型)+'，8 位 '+色彩+'，'+str(版本.宽度)+'x'+str(版本.高度)+'）'

    @classmethod
    def 归一化图诊断(类,文件列表:list,提供方消息:str,提供方详情:str)->str:
        '把拒图归到实际上传出现'
        精确=None
        for 文件项 in 文件列表:
            if 类.点名文件号(提供方详情,文件项.文件标识):
                精确=文件项
                break
        目标=精确 if 精确 is not None else (文件列表[0] if len(文件列表)==1 else None)
        if 目标 is not None:
            return 'DeepSeek 拒绝了已归一化的图片 '+类.事实串(目标)+'：'+提供方消息+'。提供方拒绝的是 harness 已经归一化过的字节；PNG、JPEG、WebP 与 GIF 仍然是受支持的输入格式。'
        候选={}
        for 文件项 in 文件列表:
            候选[文件项.版本.变体标识+'\0'+str(文件项.位置.消息)+'\0'+str(文件项.位置.图片)]=文件项
        return 'DeepSeek 拒绝了一张已归一化的请求图片：'+提供方消息+'。候选图片：'+'; '.join(类.事实串(文件项) for 文件项 in 候选.values())+'。提供方拒绝的是 harness 已经归一化过的字节；PNG、JPEG、WebP 与 GIF 仍然是受支持的输入格式。'

class 请求文件:
    '一次模型请求拥有的 Files 状态，至多一次陈旧 id 重试'
    def __init__(自身,文件仓:深求文件仓,连接:文件连接,政策:文件政策,超时毫秒:int|float,活动:可调用):
        '记下文件仓、连接、政策与活动脉冲'
        自身.文件仓=文件仓
        自身.连接=连接
        自身.政策=政策
        自身.超时毫秒=超时毫秒
        自身.活动=活动
        自身.用过的出现=[]
        自身.已重试=False

    def 开始尝试(自身):
        '下一次 HTTP 序列化前清空出现跟踪'
        自身.用过的出现=[]

    def 解析(自身,版本:请求图像附件,位置:图片位置)->object:
        '在自己的上传截止下解析一张保留图'
        时限=到点句柄.建立截止(自身.超时毫秒,'DEEPSEEK_FILES_API_TIMEOUT')
        try:
            解析=自身.文件仓.确保已上传(版本,自身.连接,自身.政策)
            到期=超时取值工具.取超时原因(时限,'DEEPSEEK_FILES_API_TIMEOUT')
            if 到期 is not None:
                raise 到期
        except Exception as 错误:
            到期=超时取值工具.取超时原因(错误,'DEEPSEEK_FILES_API_TIMEOUT')
            if 到期 is None:
                到期=超时取值工具.取超时原因(时限,'DEEPSEEK_FILES_API_TIMEOUT')
            if 到期 is not None:
                raise 到期
            raise 文件解析失败(错误)
        finally:
            时限.释放()
        自身.活动()
        自身.用过的出现.append(用过的出现(版本,解析.记录.文件标识,位置))
        return 解析.记录.文件标识

    def 重试(自身,详情:str)->bool:
        '作废被拒映射；仅第一次陈旧 id 允许再发请求'
        if len(自身.用过的出现)==0 or not 请求文件诊断.拒文件号(详情):
            return False
        for 文件项 in 请求文件诊断.陈旧映射(自身.用过的出现,详情):
            自身.文件仓.作废(文件项.版本,文件项.文件标识,自身.连接)
        if 自身.已重试:
            return False
        自身.已重试=True
        return True

    def 错误消息(自身,状态:int,消息:str,详情:str)->str:
        '把归一化图拒绝归到实际上传出现'
        if 状态==400 and len(自身.用过的出现)>0 and 请求文件诊断.拒归一化图(详情):
            return 请求文件诊断.归一化图诊断(自身.用过的出现,消息,详情)
        return 消息
