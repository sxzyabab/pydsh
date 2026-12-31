'面向第一版按行发布的流式终端控制清洗器'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import utf8字节数,重载运算符

@数据类(frozen=True)
class 清洗分片:
    '一分片的可见文本。没有提示符尾巴时尾巴是 None'
    文本:str
    提示符:bool
    提示符尾巴:object=None

#bash 用 OSC 133;D; 标出提示符，正文固定为 dsh>
提示符标记前缀='133;D;'
受控提示符='dsh> '

def 归一化终端文本(文本:str)->str:
    'CRLF 和单独的 CR 收成 LF，并去掉 BEL。'
    return 文本.replace('\r\n','\n').replace('\r','\n').replace('\x07','')

class 终端清洗器:
    '只剥 CSI、OSC 和短转义，不做完整终端仿真。'
    def __init__(自身,最大挂起字节:int):
        '挂起缓冲字节上限'
        自身.挂起=''
        自身.丢弃模式=None
        自身.丢弃OSC半截转义=False
        自身.挂起回车=False
        自身.跟踪提示符尾巴=False
        自身.最大挂起字节=最大挂起字节

    @重载运算符('<<')
    def 推入(自身,分片:str)->清洗分片:
        '消费一块已解码的终端数据；返回可打印文本，以及私有提示符标记是否完成'
        自身.挂起+=自身.丢掉前缀(分片)
        正文=''
        提示符=False
        带尾巴=自身.跟踪提示符尾巴
        提示符尾巴=''
        下标=0
        def 追加正文(片段:str):
            '追加可打印文本，跟踪尾巴时同步追加'
            nonlocal 正文,提示符尾巴
            正文+=片段
            if 自身.跟踪提示符尾巴:
                提示符尾巴+=片段
        #没写完的 ESC 留在挂起里，等下一块再扫
        while 下标<len(自身.挂起):
            转义=自身.挂起.find('\x1b',下标)
            if 转义<0:
                追加正文(自身.挂起[下标:])
                下标=len(自身.挂起)
                break
            追加正文(自身.挂起[下标:转义])
            if 转义+1>=len(自身.挂起):
                下标=转义
                break
            种类=自身.挂起[转义+1]
            #OSC 以 BEL 或 ST 结束；133;D; 从标记后重计提示符尾巴
            if 种类==']':
                响铃=自身.挂起.find('\x07',转义+2)
                串终止=自身.挂起.find('\x1b\\',转义+2)
                结束=-1
                if 响铃>=0 and 串终止>=0:
                    结束=min(响铃+1,串终止+2)
                elif 响铃>=0:
                    结束=响铃+1
                elif 串终止>=0:
                    结束=串终止+2
                if 结束<0:
                    下标=转义
                    break
                终止字节=1 if 自身.挂起[结束-1]=='\x07' else 2
                内容=自身.挂起[转义+2:结束-终止字节]
                if 内容.startswith(提示符标记前缀):
                    提示符=True
                    自身.跟踪提示符尾巴=True
                    带尾巴=True
                    提示符尾巴=''
                下标=结束
                continue
            #CSI 最终字节在 0x40 到 0x7e；没到就整段留下
            if 种类=='[':
                结束=转义+2
                while 结束<len(自身.挂起):
                    字节值=ord(自身.挂起[结束])
                    if 字节值>=0x40 and 字节值<=0x7e:
                        break
                    结束+=1
                if 结束>=len(自身.挂起):
                    下标=转义
                    break
                下标=结束+1
                continue
            #两字节转义族（保存/恢复光标等）
            下标=转义+2
        自身.挂起=自身.挂起[下标:]
        自身.强制挂起上限()
        if 带尾巴:
            return 清洗分片(自身.归一化文本(正文),提示符,提示符尾巴)
        return 清洗分片(自身.归一化文本(正文),提示符)

    def 冲掉(自身)->str:
        'PTY 退出时冲掉尾部可打印碎片；未完成转义丢弃'
        正文='' if 自身.挂起.startswith('\x1b') else 自身.挂起
        自身.挂起=''
        自身.丢弃模式=None
        自身.丢弃OSC半截转义=False
        自身.跟踪提示符尾巴=False
        归一=自身.归一化文本(正文)
        if not 自身.挂起回车:
            return 归一
        自身.挂起回车=False
        return 归一+'\n'

    def 归一化文本(自身,文本:str)->str:
        '接上挂起回车后做 CRLF/BEL 处理'
        完整=('\r'+文本) if 自身.挂起回车 else 文本
        自身.挂起回车=False
        #块尾单独的 CR 先挂起，下一块可能是 CRLF 的后半
        if 完整.endswith('\r'):
            完整=完整[:-1]
            自身.挂起回车=True
        return 归一化终端文本(完整)

    def 强制挂起上限(自身):
        '超限则按序列种类进入丢弃模式并清空缓冲'
        if utf8字节数(自身.挂起)<=自身.最大挂起字节:
            return
        #第二字节是 ] 则整段按 OSC 丢，否则按 CSI
        自身.丢弃模式='osc' if len(自身.挂起)>1 and 自身.挂起[1]==']' else 'csi'
        自身.挂起=''

    def 丢掉前缀(自身,分片:str)->str:
        '丢掉跨分片的未完成控制序列，返回其后正文'
        if 自身.丢弃模式 is None:
            return 分片
        #CSI 丢到最终字节 0x40–0x7e，其后才是正文
        if 自身.丢弃模式=='csi':
            下标=0
            while 下标<len(分片):
                字节值=ord(分片[下标])
                if 字节值>=0x40 and 字节值<=0x7e:
                    自身.丢弃模式=None
                    return 分片[下标+1:]
                下标+=1
            return ''
        下标=0
        #OSC 以 BEL 或 ST 结束；ESC 落在块尾时记下半截
        if 自身.丢弃OSC半截转义:
            自身.丢弃OSC半截转义=False
            if 分片.startswith('\\'):
                自身.丢弃模式=None
                return 分片[1:]
        while 下标<len(分片):
            if 分片[下标]=='\x07':
                自身.丢弃模式=None
                return 分片[下标+1:]
            if 分片[下标]=='\x1b':
                if 下标+1<len(分片) and 分片[下标+1]=='\\':
                    自身.丢弃模式=None
                    return 分片[下标+2:]
                if 下标+1==len(分片):
                    自身.丢弃OSC半截转义=True
            下标+=1
        return ''
