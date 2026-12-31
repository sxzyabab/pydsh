'内容身份到终端身份的记录彼此独立，并发写入不会互相覆盖'
from __future__ import annotations
lazy import json
lazy import re
lazy from ....基础设施.通用工具 import 紧凑json编码#键里要放数组
lazy from .命令解释器偏好 import 存储工具,日志工具

__all__=['终端绑定']

前缀='dsh.terminal.binding.v1.'#浏览器里已经在用的键前缀
身份形态=re.compile(r'^[\w-]{1,128}\Z',re.ASCII)


class 终端绑定:
    '按会话和全局唯一的内容身份保存恢复目标'
    def __init__(自身):
        '只准备内存。存储在每次读写时再碰'
        自身._内存={}#键到终端身份

    def 获取(自身,会话标识:str,内容标识:str)->str|None:
        '读取已保存的目标。存储不可用时保留这个窗口已经知道的值'
        存储键=自身._拼存储键(会话标识,内容标识)
        内存身份=自身._内存.get(存储键)#这个窗口写过的优先于存储
        if 内存身份 is not None:
            return 内存身份
        try:#存储不可用则当没有
            存储=存储工具.当前存储()
            if 存储 is None:#后台调用或没有页
                return None
            原始=存储.getItem(存储键)
            if 原始 is None:
                return None
            身份文本=json.loads(原始)
            if not isinstance(身份文本,str) or 身份形态.match(身份文本) is None:#持久化里必须是合法身份字符串
                return None
            自身._内存[存储键]=身份文本
            return 身份文本
        except Exception as 存储不可用:
            return None

    def 设置(自身,会话标识:str,内容标识:str,标识:str):
        '在宿主分配开始前保存身份'
        存储键=自身._拼存储键(会话标识,内容标识)
        自身._内存[存储键]=标识#先记住，存储失败也不撤回
        try:
            存储=存储工具.当前存储()
            if 存储 is None:#后台调用或没有页
                return
            存储.setItem(存储键,紧凑json编码(标识))#存成 JSON 字符串
        except Exception as 错误:
            日志工具.记日志('终端绑定保存失败：',错误)

    def 删除(自身,会话标识:str,内容标识:str):
        '关闭意图已经保存之后，去掉这个内容的目标'
        存储键=自身._拼存储键(会话标识,内容标识)
        自身._内存.pop(存储键,None)
        try:#存储失败不把内存加回来
            存储=存储工具.当前存储()
            if 存储 is None:#后台调用或没有页
                return
            存储.removeItem(存储键)
        except Exception as 错误:
            日志工具.记日志('终端绑定清理失败：',错误)

    def 清空(自身):
        '界面拆除时放开缓存。不删存储里的绑定'
        自身._内存.clear()

    def _拼存储键(自身,会话标识:str,内容标识:str)->str:
        '会话和内容身份组成的存储键'
        return 前缀+紧凑json编码([会话标识,内容标识])#稳定 JSON 数组
