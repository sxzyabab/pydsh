'glob 与 grep 共用：以前台参数跑打包的 ripgrep，取完整 stdout，并尽力把超额结果存出去'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,posixpath,re
lazy from dataclasses import dataclass
lazy from pathlib import PurePath
lazy from .异常 import 搜索模式非法,搜索失败,搜索输出过大
lazy from ...工具输出.溢出 import 保存请求,溢出来源
lazy from ...子进程.本地子进程 import 本地子进程错误
lazy from ...基础设施.通用工具 import utf8字节数
lazy from ...工具.ripgrep import ripgrep工具,启动 as 启动ripgrep
lazy from ...子进程.子进程 import 启动规格,三路输入输出,收集模式
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...子进程.子进程 import 一次读取
    from ...工具输出.溢出 import 溢出引用

原始输出最大字节=20_000_000
搜索超时毫秒=30_000
搜索标准错误最大字节=64*1024
搜索宽限毫秒=3_000
搜索元最大字节=65_536

非法模式=re.compile(r'regex parse error|error parsing glob',re.I|re.ASCII)
版本库目录=('.git','.svn','.hg','.bzr','.jj','.sl')

@dataclass(frozen=True)
class 搜索运行:
    '一次 rg 跑完后留给工具的结果。退出码 1 时零命中为真'
    标准输出:str
    零命中:bool
    工作目录:str

class 搜索管道工具:
    '打包 ripgrep 的拉起、glob 到正则的匹配，以及工作目录相关的路径换算'

    @staticmethod
    def 当前工作目录(上下文:上下文,执行:工具执行)->str:
        '没有智能体时用进程当前目录，有则用会话目录'
        智能体=执行.智能体
        if 智能体 is None:
            return os.getcwd()
        return 上下文.workingDirectory.确保目录(智能体)

    @staticmethod
    def 打包ripgrep可用()->bool:
        '有打包的 ripgrep 附属程序时为真。缺失时调用方走本地 Python 回退'
        try:
            ripgrep工具.解析路径()
            return True
        except RuntimeError:
            return False

    @staticmethod
    def 展开花括号(模式:str)->list:
        '展开 {a,b} 交替，支持嵌套。没有花括号时原样交回一项'
        起始=-1
        深度=0
        for 下标,字符 in enumerate(模式):
            if 字符=='{':
                if 深度==0:
                    起始=下标
                深度+=1
            elif 字符=='}' and 深度>0:
                深度-=1
                if 深度==0:
                    选项=[]
                    当前=[]
                    项深度=0
                    for 项字符 in 模式[起始+1:下标]:
                        if 项字符=='{':
                            项深度+=1
                        elif 项字符=='}':
                            项深度-=1
                        elif 项字符==',' and 项深度==0:
                            选项.append(''.join(当前))
                            当前=[]
                            continue
                        当前.append(项字符)
                    选项.append(''.join(当前))
                    展开列表=[]
                    for 选项文本 in 选项:
                        展开列表.extend(搜索管道工具.展开花括号(模式[:起始]+选项文本+模式[下标+1:]))
                    return 展开列表
        return [模式]

    @staticmethod
    def 通配子模式转正则(子模式:str)->str:
        '一条没有花括号的 glob 转正则。** 跨目录，* 与 ? 不跨目录'
        段列表=['^']
        下标=0
        while 下标<len(子模式):
            字符=子模式[下标]
            if 字符=='*':
                if 下标+1<len(子模式) and 子模式[下标+1]=='*':
                    if 下标+2<len(子模式) and 子模式[下标+2]=='/':
                        段列表.append('(?:.*/)?')
                        下标+=3
                        continue
                    段列表.append('.*')
                    下标+=2
                    continue
                段列表.append('[^/]*')
                下标+=1
            elif 字符=='?':
                段列表.append('[^/]')
                下标+=1
            elif 字符=='[':
                结束=子模式.find(']',下标+1)
                if 结束<0:
                    raise 搜索模式非法('glob 的模式被拒绝：缺少 ]')
                类内容=子模式[下标+1:结束]
                if 类内容.startswith('!'):
                    类内容='^'+类内容[1:]
                段列表.append('['+类内容+']')
                下标=结束+1
            else:
                段列表.append(re.escape(字符))
                下标+=1
        段列表.append('$')
        return ''.join(段列表)

    @staticmethod
    def 路径匹配通配(模式:str,相对路径:str)->bool:
        '按 ripgrep --glob 惯例匹配：没有 / 的模式在任意深度匹配基名'
        标准路径=相对路径.replace(os.sep,'/').replace('\\','/')
        候选模式=posixpath.normpath(模式.replace(os.sep,'/').replace('\\','/'))
        否定=候选模式.startswith('!')
        if 否定:
            候选模式=候选模式[1:]
        命中=False
        for 子模式 in 搜索管道工具.展开花括号(候选模式):
            待匹配=标准路径
            if '/' not in 子模式:
                待匹配=标准路径.rsplit('/',1)[-1]
            try:
                匹配=re.match(搜索管道工具.通配子模式转正则(子模式),待匹配) is not None
            except re.error as 错误:
                raise 搜索模式非法('glob 的模式被拒绝：'+str(错误)) from 错误
            if 匹配:
                命中=True
                break
        return (not 命中) if 否定 else 命中

    @staticmethod
    def 归类运行失败(工具名:str,退出码:int,标准错误文本:str,标准错误已截断:bool)->搜索模式非法|搜索失败:
        """把 0 和 1 以外的退出码归成领域失败：ripgrep 拒绝正则或 glob 时是搜索模式非法，其余是搜索失败。
        没有 shell，因此不会出现 exit 127。启动失败在拉起时拒绝。
        """
        文本=标准错误文本.strip()
        if len(文本)==0:
            摘录=''
        elif 标准错误已截断:
            摘录=文本+' [标准错误已截断]'
        else:
            摘录=文本
        if 非法模式.search(摘录) is not None:
            return 搜索模式非法(工具名+' 的模式被 ripgrep 拒绝：'+摘录)
        if len(摘录)>0:
            后缀=': '+摘录
        else:
            后缀=''
        return 搜索失败(工具名+' 搜索失败（退出码 '+str(退出码)+'）'+后缀)

    @staticmethod
    def 完整标准输出(工具名:str,标准输出:一次读取,原始输出最大字节值:int)->str:
        """取完整 stdout。lossy 为真，或 UTF-8 字节超过 rawOutputMaxBytes，都抛搜索输出过大，不解析残缺输出。
        text、lossy 是子进程收集结果的字段，只在这里读。
        """
        收窄='请收窄 pattern、path 或 include 后重试'
        if 标准输出.有损 is not True:
            内存文本='' if 标准输出.文本 is None else 标准输出.文本
            内联字节=utf8字节数(内存文本)
            if 内联字节>原始输出最大字节值:
                raise 搜索输出过大(
                    工具名+' 产生了 '+str(内联字节)+' 字节原始输出，超过 '+str(原始输出最大字节值)+' 字节上限；'+收窄
                )
            return 内存文本
        raise 搜索输出过大(
            工具名+' 产生的原始输出超过子进程接缝在 '+str(原始输出最大字节值)+' 字节上限内所保留的量；'+收窄
        )

    @staticmethod
    def 执行ripgrep(上下文:上下文,执行:工具执行,工具名:str,参数向量:list,原始输出最大字节值:int,宽限毫秒:int,标准错误最大字节值:int)->搜索运行:
        '以前台 argv 跑打包的 ripgrep，并前置 --no-config，避免宿主 RIPGREP_CONFIG_PATH 注入 --pre。'
        #没有智能体时用进程当前目录，有则用会话目录
        工作目录=搜索管道工具.当前工作目录(上下文,执行)
        try:
            句柄=启动ripgrep(上下文.subprocess,启动规格(
                tuple(参数向量),
                工作目录,
                三路输入输出('ignore',收集模式(原始输出最大字节值),收集模式(标准错误最大字节值)),
                宽限毫秒,
            ))
        except (本地子进程错误,OSError,RuntimeError) as 错误:
            raise 搜索失败(工具名+' 无法启动搜索命令（ripgrep 启动失败）') from 错误
        try:
            句柄.完成.wait()#本地句柄的完成是 Event，退出事实另存在 退出事实[0]
        except (本地子进程错误,OSError) as 错误:
            raise 搜索失败(工具名+' 无法启动搜索命令（ripgrep 启动失败）') from 错误
        结局=句柄.退出事实[0]
        已收集=句柄.收集
        标准输出读取器=None if 已收集 is None else 已收集.标准输出
        标准错误读取器=None if 已收集 is None else 已收集.标准错误
        if 标准输出读取器 is None or 标准错误读取器 is None:
            raise 搜索失败(工具名+' 的搜索命令没有收集到输出流')
        标准输出=标准输出读取器.自偏移读取(0)
        标准错误=标准错误读取器.自偏移读取(0)
        if 标准输出 is None or 标准错误 is None:
            raise 搜索失败(工具名+' 的搜索命令没有收集到输出流')
        #退出码 0 是有结果，1 是零结果；信号或其它码都是搜索失败
        信号名=None if 结局 is None else 结局.信号
        退出码=None if 结局 is None else 结局.退出码
        if 信号名 is not None or 退出码 is None:
            信号展示=信号名 if 信号名 is not None else '（未知）'
            raise 搜索失败(工具名+' 的搜索命令被信号 '+str(信号展示)+' 杀死')
        if 退出码!=0 and 退出码!=1:
            错误文本='' if 标准错误.文本 is None else 标准错误.文本
            raise 搜索管道工具.归类运行失败(工具名,退出码,错误文本,bool(标准错误.有损))
        return 搜索运行(搜索管道工具.完整标准输出(工具名,标准输出,原始输出最大字节值),退出码==1,工作目录)

    @staticmethod
    def 改成工作目录相对(路径:str,工作目录:str)->str:
        """工作目录里的绝对路径改成相对路径，供展示。相对路径和工作目录外的路径原样返回。工作目录本身展示为 .
        """
        纯路径=PurePath(路径)
        if not 纯路径.is_absolute():
            return 路径
        try:
            相对=纯路径.relative_to(工作目录)
        except ValueError:
            return 路径
        if 相对==PurePath('.'):
            return '.'
        return str(相对)

    @staticmethod
    def 尽力保存格式化结果(上下文:上下文,执行:工具执行,建议名:str,内容:str)->溢出引用|None:
        """有会话所有者和 spillStore 时，把完整格式化结果存出去。存不成时记一条警告并返回 None，搜索本身仍算成功。
        agent、name、callId 是执行身份的线上字段，id 是会话头字段，只在这里读。
        """
        智能体=执行.智能体
        if 智能体 is None:
            会话标识=None
        else:
            会话头=智能体.session.header
            会话标识=会话头['id'] if 'id' in 会话头 else None
        工具名=执行.工具名
        if 会话标识 is None:
            上下文.日志.警告('tool-fs-search：'+str(工具名)+' 的结果没有会话所有者，完整结果未保存')
            return None
        溢出存储=上下文.获取服务('spillStore',False)
        if 溢出存储 is None:
            上下文.日志.警告('tool-fs-search：未加载 ctx.spillStore 后端，'+str(工具名)+' 的完整结果未保存')
            return None
        调用标识=执行.调用号
        保存=保存请求(会话标识,建议名,内容,溢出来源('result',工具名,调用标识))
        try:
            return 溢出存储.保存文本(保存)
        except (OSError,NotImplementedError) as 错误:
            上下文.日志.警告('tool-fs-search：'+str(工具名)+' 的 saveText 失败：'+str(错误)+'；完整结果未保存')
            return None
