'发现指令文件，并按字节上限读取。三分状态：存在是普通文件，确认没有是确认缺席，暂时读不到不能当成没有。位置键、候选组、基线的定义在 .namespace 的渲染模块'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,stat,math
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from ...基础设施.通用工具 import utf8字节数,相对正斜杠路径
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from .配置 import 智能体主目录展示
lazy from .异常 import 智能体命令错误
lazy from .摘要 import 指令摘要工具
lazy from ...文件系统.文件系统 import 文件系统错误,路径不存在
lazy from .渲染 import (
    指令位置工具,
    基线渲染结果,
    渲染选项,
    指令文件,
    用户全局目录,
    用户全局目录列表,
    用户全局文件,
)
if 仅类型检查:
    from .配置 import 运行时配置记录

读取块字符数=65536#宿主逐块读取的块大小


@数据类(frozen=True)
class 全局根记录:
    '一个用户全局目录。目录名用来对位置键，家目录和展示是两条不同的拼法'
    目录:str
    家目录:str
    展示:str


@数据类(frozen=True)
class 探测信息:
    '一次存在探测带回来的大小、稳定目标和版本。缺席的是 None'
    大小:object=None
    目标:object=None
    版本:object=None


@数据类(frozen=True)
class 文件存在:
    '路径上是一个普通文件'
    信息:探测信息


@数据类(frozen=True)
class 文件确认没有:
    '宿主或提供方确认这个路径上什么都没有'


@数据类(frozen=True)
class 文件暂时读不到:
    '提供方出错，无法确认有没有。调用方不能当成缺席'


@数据类(frozen=True)
class 位置路径:
    '一个位置键落到的绝对路径和展示路径'
    绝对路径:str
    展示路径:str


@数据类(frozen=True)
class 位置存在:
    '这个位置上有普通文件'
    文件:指令文件


@数据类(frozen=True)
class 位置确认没有:
    '这个位置上确认没有文件'


@数据类(frozen=True)
class 位置暂时读不到:
    '这个位置暂时读不到，整组比对要退回'


@数据类(frozen=True)
class 基线文件集:
    '一次基线加载。渲染文本是模型看见的那一段，纳入是语义上被它代表的文件'
    渲染文本:str
    观察:tuple
    去重:tuple
    纳入:tuple


class 文件探测工具:
    '一次存在探测：宿主或提供方的状态查询，以及某个位置键上的探测'
    @staticmethod
    def 是否缺失路径错误(错误:object)->bool:
        '宿主 ENOENT 或 ENOTDIR。这是确认没有，和暂时读不到要分开'
        return isinstance(错误,FileNotFoundError)

    @staticmethod
    def 用宿主读取(路径:str)->文件存在|文件确认没有|文件暂时读不到:
        '没有提供方时用宿主 stat。非普通文件算确认没有'
        try:
            路径元数据=os.stat(路径)
        except OSError as 错误:
            return 文件确认没有() if 文件探测工具.是否缺失路径错误(错误) else 文件暂时读不到()
        if not stat.S_ISREG(路径元数据.st_mode):
            return 文件确认没有()
        return 文件存在(探测信息(路径元数据.st_size))

    @staticmethod
    def 用提供方读取(路径:str,文件系统:object)->文件存在|文件确认没有|文件暂时读不到:
        '先解析稳定目标再取状态。提供方抛错一律算暂时读不到，不把失败当成没有'
        try:
            稳定目标=文件系统.解析(路径)
            路径元数据=文件系统.状态(稳定目标)
        except 文件系统错误:
            return 文件暂时读不到()
        if 路径元数据 is None or 路径元数据.类型!='file':
            return 文件确认没有()
        return 文件存在(探测信息(路径元数据.大小,稳定目标,路径元数据.版本))

    @staticmethod
    def 读取(路径:str,文件系统:object|None=None)->文件存在|文件确认没有|文件暂时读不到:
        '没有提供方走宿主，有提供方走提供方'
        if 文件系统 is None:
            return 文件探测工具.用宿主读取(路径)
        return 文件探测工具.用提供方读取(路径,文件系统)

    @staticmethod
    def 根标记是否存在(路径:str,文件系统:object|None=None)->bool:
        '确认缺席为假。其他失败上抛，发现项目根必须停，不能换成别的目录'
        if 文件系统 is not None:
            try:
                return 文件系统.状态(文件系统.解析(路径)) is not None
            except 文件系统错误 as 错误:
                if isinstance(错误,路径不存在):
                    return False
                raise
        try:
            os.stat(路径)
        except OSError as 错误:
            if 文件探测工具.是否缺失路径错误(错误):
                return False
            raise
        return True

    @staticmethod
    def 查看位置(位置键:str,项目根:str,运行时配置:运行时配置记录,文件系统:object)->位置存在|位置确认没有|位置暂时读不到:
        '返回三分状态。存在时 file 里带绝对路径、展示路径、目标和版本'
        位置上的路径=指令发现工具.算出位置路径(位置键,项目根,运行时配置)
        绝对路径=位置上的路径.绝对路径
        try:
            稳定目标=文件系统.解析(绝对路径)
            路径元数据=文件系统.状态(稳定目标)
        except 文件系统错误:
            return 位置暂时读不到()
        if 路径元数据 is None or 路径元数据.类型!='file':
            return 位置确认没有()
        return 位置存在(指令文件(
            绝对路径,
            位置上的路径.展示路径,
            None,
            路径元数据.大小,
            稳定目标,
            路径元数据.版本,
        ))


class 指令发现工具:
    '从用户全局根和项目目录里发现指令文件，并算出位置键落到哪个绝对路径'
    @staticmethod
    def 寻找项目根(工作目录:str,项目根标记:tuple,文件系统:object|None=None)->str:
        '从工作目录向上，找到第一个含有根标记的目录。一个标记都没有时回到工作目录'
        当前目录=os.path.abspath(工作目录)
        while True:
            for 标记名 in 项目根标记:
                if 文件探测工具.根标记是否存在(os.path.join(当前目录,标记名),文件系统):
                    return 当前目录
            上级目录=os.path.dirname(当前目录)
            if 上级目录==当前目录:
                return os.path.abspath(工作目录)
            当前目录=上级目录

    @staticmethod
    def 列出从外层走到内层(外层目录:str,内层目录:str)->list:
        '两端都在，外层在前。走到文件系统根还没碰上外层就停'
        向上收集的目录=[]
        当前目录=os.path.abspath(内层目录)
        外层绝对路径=os.path.abspath(外层目录)
        while 当前目录!=外层绝对路径:
            向上收集的目录.append(当前目录)
            上级目录=os.path.dirname(当前目录)
            if 上级目录==当前目录:
                break
            当前目录=上级目录
        向上收集的目录.append(外层绝对路径)
        向上收集的目录.reverse()
        return 向上收集的目录

    @staticmethod
    def 列出触及路径的目录(工作目录:str,触及路径:str)->list:
        '不含工作目录本身。触及文件不在工作目录里面时为空'
        工作目录绝对路径=os.path.abspath(工作目录)
        if os.path.isabs(触及路径):
            目标路径=os.path.abspath(触及路径)
        else:
            目标路径=os.path.abspath(os.path.join(工作目录绝对路径,触及路径))
        目标目录=os.path.dirname(目标路径)
        相对路径=os.path.relpath(目标目录,工作目录绝对路径)
        if 相对路径=='.' or 相对路径.startswith('..') or os.path.isabs(相对路径):
            return []
        return 指令发现工具.列出从外层走到内层(工作目录绝对路径,目标目录)[1:]

    @staticmethod
    def 计算相对展示路径(项目根:str,路径:str)->str:
        '相对项目根，并且首段不得占用 user-global、agents-global 这两个目录名'
        return 指令位置工具.转义项目路径(相对正斜杠路径(路径,项目根))

    @staticmethod
    def 列出用户全局根(家目录配置:运行时配置记录)->list:
        '家目录在前，共享智能体根在后。这个顺序决定谁先占领重复内容'
        用户全局根记录=[]
        for 目录名 in 用户全局目录列表:
            if 目录名==用户全局目录:
                用户全局根记录.append(全局根记录(目录名,家目录配置.家目录,主目录路径工具.主目录展示(家目录配置.家目录)))
            else:
                用户全局根记录.append(全局根记录(
                    目录名,
                    家目录配置.智能体家目录,
                    智能体主目录展示(家目录配置.智能体家目录),
                ))
        return 用户全局根记录

    @staticmethod
    def 列出目录里存在的指令文件(目录:str,项目根:str,候选文件名:tuple,文件系统:object|None=None)->list:
        '按给出的文件名顺序，收集这个目录里存在的指令文件'
        这个目录里存在的文件=[]
        for 文件名 in 候选文件名:
            路径=os.path.join(目录,文件名)
            存在状态=文件探测工具.读取(路径,文件系统)
            if isinstance(存在状态,文件存在):
                信息=存在状态.信息
                这个目录里存在的文件.append(指令文件(
                    路径,
                    指令发现工具.计算相对展示路径(项目根,路径),
                    None,
                    信息.大小,
                    信息.目标,
                    信息.版本,
                ))
                continue
            if isinstance(存在状态,(文件确认没有,文件暂时读不到)):
                continue
            raise 智能体命令错误('指令文件探测走到了不该到的分支')
        return 这个目录里存在的文件

    @staticmethod
    def 发现指令文件(运行时配置:运行时配置记录,工作目录:str,项目根:str,文件系统:object|None=None)->list:
        '先两个用户全局根，再从项目根走到工作目录。绝对路径相同的只留第一次'
        发现到的指令文件=[]
        已经见过的绝对路径=set()

        def 按绝对路径收进(这份文件:指令文件):
            '绝对路径已经见过就跳过'
            if 这份文件.绝对路径 in 已经见过的绝对路径:
                return
            已经见过的绝对路径.add(这份文件.绝对路径)
            发现到的指令文件.append(这份文件)

        for 用户全局根 in 指令发现工具.列出用户全局根(运行时配置):
            绝对路径=os.path.join(用户全局根.家目录,用户全局文件)
            存在状态=文件探测工具.读取(绝对路径,文件系统)
            if isinstance(存在状态,文件存在):
                信息=存在状态.信息
                按绝对路径收进(指令文件(
                    绝对路径,
                    用户全局根.展示+'/'+用户全局文件,
                    None,
                    信息.大小,
                    信息.目标,
                    信息.版本,
                ))
                continue
            if isinstance(存在状态,(文件确认没有,文件暂时读不到)):
                continue
            raise 智能体命令错误('指令文件探测走到了不该到的分支')
        for 目录 in 指令发现工具.列出从外层走到内层(项目根,工作目录):
            for 这一批候选文件名 in (运行时配置.指令文件候选,运行时配置.本地指令文件候选):
                for 这一份文件 in 指令发现工具.列出目录里存在的指令文件(目录,项目根,这一批候选文件名,文件系统):
                    按绝对路径收进(这一份文件)
        return 发现到的指令文件

    @staticmethod
    def 算出位置路径(位置键:str,项目根:str,运行时配置:运行时配置记录)->位置路径:
        '用户全局目录用对应家目录，其余目录相对项目根'
        目录与文件名=指令位置工具.拆开键(位置键)
        目录=目录与文件名.目录
        候选文件名=目录与文件名.候选文件名
        命中的用户全局根=None
        for 用户全局根 in 指令发现工具.列出用户全局根(运行时配置):
            if 用户全局根.目录==目录:
                命中的用户全局根=用户全局根
                break
        if 命中的用户全局根 is not None:
            绝对目录=命中的用户全局根.家目录
        elif 目录=='.':
            绝对目录=项目根
        else:
            绝对目录=os.path.join(项目根,目录)
        绝对路径=os.path.join(绝对目录,候选文件名)
        if 命中的用户全局根 is None:
            展示路径=指令发现工具.计算相对展示路径(项目根,绝对路径)
        else:
            展示路径=命中的用户全局根.展示+'/'+候选文件名
        return 位置路径(绝对路径,展示路径)

    @classmethod
    def 加载基线(类,运行时配置:运行时配置记录,工作目录:str,项目根:str,替换先前基线:object,文件系统:object|None=None)->基线文件集|None:
        '加载一份基线，以及渲染后留下的文件。预算或单文件上限不是正有限数时为 None'
        if 运行时配置.最大字节<=0 or not math.isfinite(运行时配置.最大字节):
            return None
        if 运行时配置.最大源字节<=0 or not math.isfinite(运行时配置.最大源字节):
            return None
        发现到的指令文件=类.发现指令文件(运行时配置,工作目录,项目根,文件系统)
        读出正文的文件=[]
        for 发现项 in 发现到的指令文件:
            正文=指令读取工具.按字节上限读取正文(发现项,运行时配置.最大源字节,文件系统)
            if 正文 is not None:
                读出正文的文件.append(替换(发现项,内容=正文))
        去重后留下的文件=指令读取工具.按候选组去掉内容重复(读出正文的文件)
        if len(去重后留下的文件)==0:
            if 替换先前基线 is not True:
                return None
            渲染结果=基线渲染结果.生成((),渲染选项(运行时配置.最大字节,True))
            return 基线文件集(渲染结果.文本,(),(),渲染结果.纳入)
        渲染结果=基线渲染结果.生成(去重后留下的文件,渲染选项(运行时配置.最大字节,替换先前基线))
        去重后留下的绝对路径=set(发现项.绝对路径 for 发现项 in 去重后留下的文件)
        内容重复的文件=[发现项 for 发现项 in 读出正文的文件 if 发现项.绝对路径 not in 去重后留下的绝对路径]
        return 基线文件集(渲染结果.文本,tuple(读出正文的文件),tuple(内容重复的文件),渲染结果.纳入)


class 指令读取工具:
    '按字节上限读取一份指令文件的正文，并按候选组去掉内容重复的文件'
    @staticmethod
    def 逐块读取宿主文本(路径:str):
        '按 64KiB 产出文本'
        with open(路径,'r',encoding='utf-8') as 句柄:
            while True:
                这块文本=句柄.read(读取块字符数)
                if 这块文本=='':
                    return
                yield 这块文本

    @staticmethod
    def 按字节上限读取正文(待读文件:指令文件,单文件字节上限:int,文件系统:object|None=None)->str|None:
        '超限、文件消失或读不出来时为 None。调用方把 None 当成这份候选不可用'
        文件字节数=待读文件.大小
        if 文件字节数 is not None and 文件字节数>单文件字节上限:
            return None
        try:
            稳定目标=待读文件.目标
            if 文件系统 is None or 稳定目标 is None:
                文本块=指令读取工具.逐块读取宿主文本(待读文件.绝对路径)
            else:
                文本块=文件系统.流文本(稳定目标)
            文本片段=[]
            累计字节数=0
            for 这块文本 in 文本块:
                累计字节数+=utf8字节数(这块文本)
                if 累计字节数>单文件字节上限:
                    return None
                文本片段.append(这块文本)
        except (OSError,文件系统错误):
            return None
        return ''.join(文本片段)

    @staticmethod
    def 按候选组去掉内容重复(读出正文的文件:list)->list:
        '同一候选组里，去掉首尾空白后内容与更早文件相同的，丢掉较晚的那份。两个用户全局目录算同一组'
        每个候选组已保留的内容指纹={}
        去重后留下的文件=[]
        for 这份文件 in 读出正文的文件:
            候选组=指令位置工具.候选组(指令位置工具.所在目录(这份文件.展示路径))
            if 候选组 not in 每个候选组已保留的内容指纹:
                每个候选组已保留的内容指纹[候选组]=set()
            内容指纹=指令摘要工具.去空白(这份文件.内容)
            if 内容指纹 in 每个候选组已保留的内容指纹[候选组]:
                continue
            每个候选组已保留的内容指纹[候选组].add(内容指纹)
            去重后留下的文件.append(这份文件)
        return 去重后留下的文件

    @staticmethod
    def 按上限读取位置(待读文件:指令文件,单文件字节上限:int,文件系统:object)->指令文件|None:
        '读成功时带上探测当时的版本。不可用时为 None'
        正文=指令读取工具.按字节上限读取正文(待读文件,单文件字节上限,文件系统)
        if 正文 is None:
            return None
        return 替换(待读文件,内容=正文)
