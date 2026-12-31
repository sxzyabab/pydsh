'shell 工具共用的渲染。标记句子是给模型看的，保持原文'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...沙盒.沙盒 import 升级工具

__all__=[
    '命令渲染工具','渲染晋升文本','渲染任务读取文本',
    '一路输出','进程沙箱','前台结果','晋升结果','后台结果',
]

被杀标记=re.compile(r'\n\[killed by signal: ([^\]\n]+)\]\Z',re.ASCII)
退出标记=re.compile(r'\n\[exit code: ([0-9]+)\]\Z',re.ASCII)

@数据类(frozen=True)
class 一路输出:
    '结算后的一路收集。没有溢出文件时溢出路径为空'
    文本:str
    截断:bool
    溢出路径:object=None

    def 转字典(自身)->dict:
        '出包原键 text、truncated；有溢出文件才带 spillPath'
        字典={'text':自身.文本,'truncated':自身.截断}
        if 自身.溢出路径 is not None:
            字典['spillPath']=自身.溢出路径
        return 字典

@数据类(frozen=True)
class 进程沙箱:
    '句柄上的隔离结果，或前台结果里的沙箱投影'
    模式:str
    已拒绝:bool
    强制:object=None
    运行器失败:object=None
    写出强制:bool=False

    def 转字典(自身)->dict:
        '工具投影原键 mode、denied；空的 enforcement、runnerFailed 不写'
        字典={'mode':自身.模式,'denied':自身.已拒绝}
        if 自身.强制 is not None:
            字典['enforcement']=自身.强制
        if 自身.运行器失败 is not None:
            字典['runnerFailed']=自身.运行器失败
        return 字典

    def 成句柄字典(自身)->dict:
        '句柄结果原键。隔离路径即使强制为空也保留 enforcement'
        字典={'mode':自身.模式,'denied':自身.已拒绝}
        if 自身.写出强制 or 自身.强制 is not None:
            字典['enforcement']=自身.强制
        if 自身.运行器失败 is not None:
            字典['runnerFailed']=自身.运行器失败
        return 字典

@数据类(frozen=True)
class 前台结果:
    '工具看见的前台结局。kind 固定为 foreground'
    退出码:object
    信号:object
    已超时:bool
    已中止:bool
    超时毫秒:object
    标准输出:一路输出
    标准错误:一路输出
    沙箱:object=None
    已停止:object=None

    @classmethod
    def 从原始(类,字典:object)->前台结果:
        '出包前台字典只在这里读入，之后只走属性'
        if type(字典) is not dict:
            raise TypeError('前台结果必须是对象')
        标准输出=字典['stdout']
        标准错误=字典['stderr']
        输出溢出=None
        if 'spillPath' in 标准输出 and 标准输出['spillPath'] is not None:
            输出溢出=标准输出['spillPath']
        错误溢出=None
        if 'spillPath' in 标准错误 and 标准错误['spillPath'] is not None:
            错误溢出=标准错误['spillPath']
        沙箱=None
        if 'sandbox' in 字典 and 字典['sandbox'] is not None:
            原沙箱=字典['sandbox']
            强制=None
            if 'enforcement' in 原沙箱 and 原沙箱['enforcement'] is not None:
                强制=原沙箱['enforcement']
            运行器失败=None
            if 'runnerFailed' in 原沙箱 and 原沙箱['runnerFailed'] is not None:
                运行器失败=原沙箱['runnerFailed']
            沙箱=进程沙箱(原沙箱['mode'],原沙箱['denied'],强制,运行器失败)
        已停止=字典['stopped'] if 'stopped' in 字典 else None
        return 类(
            字典['exitCode'],
            字典['signal'],
            字典['timedOut'],
            字典['aborted'],
            字典['timeoutMs'],
            一路输出(标准输出['text'],标准输出['truncated'],输出溢出),
            一路输出(标准错误['text'],标准错误['truncated'],错误溢出),
            沙箱,
            已停止,
        )

    def 转字典(自身)->dict:
        '出包原键。沙箱和 stopped 只在有值时出现'
        字典={
            'kind':'foreground',
            'exitCode':自身.退出码,
            'signal':自身.信号,
            'timedOut':自身.已超时,
            'aborted':自身.已中止,
            'timeoutMs':自身.超时毫秒,
            'stdout':自身.标准输出.转字典(),
            'stderr':自身.标准错误.转字典(),
        }
        if 自身.沙箱 is not None:
            字典['sandbox']=自身.沙箱.转字典()
        if 自身.已停止 is not None:
            字典['stopped']=自身.已停止
        return 字典

@数据类(frozen=True)
class 晋升结果:
    '前台超时后转入后台的那一次结果'
    任务号:object
    超时毫秒:object
    输出:str

    def 转字典(自身)->dict:
        '出包原键 kind、jobId、timeoutMs、output'
        return {
            'kind':'promoted',
            'jobId':自身.任务号,
            'timeoutMs':自身.超时毫秒,
            'output':自身.输出,
        }

@数据类(frozen=True)
class 后台结果:
    '立刻转入后台时交回的任务号'
    任务号:object

    def 转字典(自身)->dict:
        '出包原键 kind、jobId'
        return {'kind':'background','jobId':自身.任务号}

@数据类(frozen=True)
class 退出状态:
    '已渲染文本末尾拆出的正文。信号与退出码只居其一'
    正文:str
    退出码:object=None
    信号:object=None

class 命令渲染工具:
    'shell 工具共用的退出状态拆分与前台结果渲染'

    @staticmethod
    def 解析退出状态(文本:str)->退出状态:
        '把已渲染结果拆成正文和退出状态。标记必须在末尾，避免正文里的同样字样被当成状态'
        信号匹配=被杀标记.search(文本)
        if 信号匹配 is not None:
            return 退出状态(文本[:信号匹配.start()],信号=信号匹配.group(1))
        退出匹配=退出标记.search(文本)
        if 退出匹配 is not None:
            return 退出状态(文本[:退出匹配.start()],退出码=int(退出匹配.group(1)))
        return 退出状态(文本,退出码=0)

    @staticmethod
    def 渲染流文本(输出:一路输出)->str:
        '截断时在文本后附上溢出文件路径'
        if 输出.截断 is not True:
            return 输出.文本
        溢出=输出.溢出路径 if 输出.溢出路径 is not None else '(不可用)'
        return 输出.文本+'\n[输出已截断；完整输出：'+溢出+']'

    @staticmethod
    def 渲染前台结果(结果:前台结果,升级模式:list|None=None)->str:
        '标准输出、带标记的标准错误、退出状态。非零退出只报告，不把这次调用标成基础设施失败'
        #正文先放标准输出，标准错误非空时以 [stderr] 接上
        if 升级模式 is None:
            升级模式=[]
        正文=命令渲染工具.渲染流文本(结果.标准输出)
        标准误文本=命令渲染工具.渲染流文本(结果.标准错误)
        if len(标准误文本)>0:
            if len(正文)>0 and not 正文.endswith('\n'):
                正文+='\n'
            正文+='[stderr]\n'+标准误文本
        if len(正文)==0:
            正文='(无输出)'
        #沙箱拒绝、超时、停止、信号或退出码按此顺序收集
        标记列表=[]
        沙箱=结果.沙箱
        if 沙箱 is not None and 沙箱.已拒绝 is True:
            标记列表.append(升级工具.沙箱拒绝标记(沙箱.模式))
            if len(升级模式)>0:
                标记列表.append(升级工具.升级提示标记('command'))
        if 结果.已超时 is True:
            标记列表.append('[在 '+str(结果.超时毫秒)+'ms 后超时]')
        if 结果.已停止 is not None:
            标记列表.append('[已停止：'+str(结果.已停止)+']')
        if 结果.信号 is not None:
            标记列表.append('[killed by signal: '+str(结果.信号)+']')
        elif 结果.退出码!=0:
            标记列表.append('[exit code: '+str(结果.退出码)+']')
        #标记为空就只给正文，否则补换行后接上
        if len(标记列表)==0:
            return 正文
        if not 正文.endswith('\n'):
            正文+='\n'
        return 正文+'\n'.join(标记列表)

def 渲染晋升文本(晋升记录:晋升结果)->str:
    '前台等到超时后，命令转入后台时给模型的说明'
    输出=晋升记录.输出
    if len(输出)>0:
        正文=输出 if 输出.endswith('\n') else 输出+'\n'
    else:
        正文=''
    return (正文+'[在 '+str(晋升记录.超时毫秒)+'ms 后仍在运行；已转入后台任务 '+str(晋升记录.任务号)+']\n'
        +'命令在后台继续运行。结束时你会收到通知；'
        +'用 job_output 读取更新的输出，用 job_kill 停止它。')

def 渲染任务读取文本(增量:str,有损:bool,溢出路径:list,沙箱:进程沙箱|None=None,升级模式:list|None=None)->str:
    '一次消费型读取后面附上丢失和沙箱说明'
    if 升级模式 is None:
        升级模式=[]
    #有损时说明内存里丢掉的输出落在哪些溢出文件
    通知列表=[]
    if 有损 is True:
        路径文=', '.join(溢出路径) if len(溢出路径)>0 else '(不可用)'
        通知列表.append('[部分输出已从内存丢弃；完整输出：'+路径文+']')
    #运行器自身失败优先于拒绝；拒绝且允许升级时再附升级提示
    if 沙箱 is not None and 沙箱.运行器失败 is True:
        通知列表.append('[sandbox: 沙箱运行器自身在 '+str(沙箱.模式)+' 模式下失败 —— 命令没有运行；这是沙箱问题，不是命令失败]')
    elif 沙箱 is not None and 沙箱.已拒绝 is True:
        通知列表.append(升级工具.沙箱拒绝标记(沙箱.模式))
        if len(升级模式)>0:
            通知列表.append(升级工具.升级提示标记('command'))
    #通知接在增量之后，中间按需补一个换行
    if len(通知列表)==0:
        return 增量
    分隔='\n' if len(增量)>0 and not 增量.endswith('\n') else ''
    return 增量+分隔+'\n'.join(通知列表)
