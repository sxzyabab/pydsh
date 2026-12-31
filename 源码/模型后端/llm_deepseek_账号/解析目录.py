'账号目录：版本门、本构建的模型知识，以及部署覆盖。版本门决定列出的模型给不给，覆盖是部署叠到本构建模型上的字段'
from __future__ import annotations
lazy import re#语义化版本
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..llm_deepseek import 适配器选项工具#覆盖与目录校验
lazy from .列举 import 不可用模型能力,客户端要求无法读取,无客户端要求,需最低客户端版本
if 仅类型检查:
    from .列举 import 列举条目,能力事实

__all__=(
    '账号目录解析器','账号目录结果','模型拒绝',
    '版本门拒绝','版本不受支持','需升级客户端',
    '目录叠加工具','语义版本工具',
)#仅中文公开名

预发布段=r'(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)'#一段预发布，不允许前导零
版本表达式=re.compile(#完整 major.minor.patch，可选 v 与构建元数据
    r'\Av?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
    r'(?:-('+预发布段+r'(?:\.'+预发布段+r')*))?'
    r'(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?\Z'
)#第 4 组是预发布，第 5 组是构建元数据

class 语义版本工具:
    '语义化版本的解析与大小比较。比较不使用原始字符串'
    @classmethod
    def 解析(类,文本:object)->tuple|None:
        '非法或带前导零的版本返回空。接受可选 v 前缀。插件市场的拆版本不接受 v 前缀，先行段保持一整段，数字标识允许前导零'
        if type(文本) is not str:
            return None
        匹配=版本表达式.fullmatch(文本)
        if 匹配 is None:
            return None
        预发=匹配.group(4)
        return (
            int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),
            None if 预发 is None else tuple(预发.split('.')),
        )

    @classmethod
    def 整理写法(类,文本:object)->str|None:
        '合法时返回去掉 v 前缀的写法；比较不使用这个字符串'
        if 类.解析(文本) is None:
            return None
        if len(文本)>0 and 文本[0] in ('v','V'):
            return 文本[1:]
        return 文本

    @classmethod
    def 比较标识(类,左标识:str,右标识:str)->int:
        '数字按数值，数字小于非数字，其余按字典序'
        左数=左标识.isascii() and 左标识.isdigit()
        右数=右标识.isascii() and 右标识.isdigit()
        if 左数 and 右数:
            左值=int(左标识)
            右值=int(右标识)
            if 左值>右值:
                return 1
            if 左值<右值:
                return -1
            return 0
        if 左数:
            return -1
        if 右数:
            return 1
        if 左标识>右标识:
            return 1
        if 左标识<右标识:
            return -1
        return 0

    @classmethod
    def 不低于(类,当前:object,要求:object)->bool:
        '任一方非法则抛 TypeError。无预发布大于同号的预发布。这是大于等于'
        当前部分=类.解析(当前)
        要求部分=类.解析(要求)
        if 当前部分 is None or 要求部分 is None:
            raise TypeError('版本号无效')
        下标=0
        while 下标<3:
            if 当前部分[下标]!=要求部分[下标]:
                return 当前部分[下标]>要求部分[下标]
            下标+=1
        左预=当前部分[3]
        右预=要求部分[3]
        if 左预 is None or 右预 is None:
            return 左预 is None#无预发布的一方更大
        长度=len(左预) if len(左预)<len(右预) else len(右预)
        下标=0
        while 下标<长度:
            标识差=类.比较标识(左预[下标],右预[下标])
            if 标识差!=0:
                return 标识差>0
            下标+=1
        return len(左预)>=len(右预)#公共前缀相同时更长的更大

@数据类(frozen=True)
class 版本门拒绝:
    '版本门不提供这条列出的模型'

@数据类(frozen=True)
class 版本不受支持(版本门拒绝):
    '本构建不认识这条模型，或它没有声明本构建读得懂的最低版本'
    种类='unsupported'

@数据类(frozen=True)
class 需升级客户端(版本门拒绝):
    '列出的模型要求更高的客户端版本'
    要求版本:str
    种类='upgrade-required'

@数据类(frozen=True)
class 模型拒绝:
    '一条列出模型与它被拒的原因'
    标识:str
    原因:版本门拒绝

@数据类(frozen=True)
class 账号目录结果:
    '提供的模型、请求解析、拒绝与诊断。模型条目是适配器选项契约里的驼峰字典'
    提供:tuple
    解析:tuple
    拒绝:tuple
    问题:tuple
    覆盖错误:tuple

class 账号目录解析器:
    '一次账号目录解析：列出、本构建支持表、部署覆盖与客户端版本'
    def __init__(自身,列出:object,支持:object,覆盖:object,路由最大令牌:object,客户端版本:object):
        '记下输入；问题与覆盖错误在解析过程中累积'
        自身.列出=列出
        自身.支持=支持
        自身.覆盖=覆盖
        自身.路由最大令牌=路由最大令牌
        自身.客户端版本=客户端版本
        自身.问题=[]
        自身.覆盖错误=[]

    @classmethod
    def 解析(类,输入:dict)->账号目录结果:
        """解析账号目录。声明了最低客户端版本就由它决定列出的模型是否可用；没有时只提供本构建支持的模型，其余列出的模型保持隐藏。
        输入含 listing、supported、overrides、routeMaxTokens、clientVersion，是调用方组好的原始字典。
        返回提供的模型、请求解析条目、拒绝与诊断
        """
        return 类(
            输入['listing'],输入['supported'],输入['overrides'],
            输入['routeMaxTokens'],输入['clientVersion'],
        ).解析目录()

    def 解析目录(自身)->账号目录结果:
        '没有成功列出时只解析本构建的模型，有列出时逐条过版本门与能力门'
        支持表={}
        for 模型 in 自身.支持:
            支持表[模型['id']]=模型
        if 自身.列出 is None:#还没有成功的列出
            解析结果=适配器选项工具.解析适配器选项(
                {'models':[自身.叠上覆盖(模型) for 模型 in 自身.支持]})['models']
            return 账号目录结果(
                tuple(解析结果),tuple(解析结果),(),tuple(自身.问题),tuple(自身.覆盖错误))#提供与解析是同一份
        提供=[]
        拒绝=[]
        for 条目 in 自身.列出:
            拒绝项=自身.判定版本门(条目,条目.标识 in 支持表)
            if 拒绝项 is not None:
                拒绝.append(模型拒绝(条目.标识,拒绝项))
                continue
            if isinstance(条目.能力,不可用模型能力):
                自身.问题.append('模型 "'+条目.标识+'" '+条目.能力.原因)
                拒绝.append(模型拒绝(条目.标识,版本不受支持()))
                continue
            基底=支持表[条目.标识] if 条目.标识 in 支持表 else {'id':条目.标识}#没有内置知识时只留 id
            提供.append(自身.叠上覆盖(目录叠加工具.叠加列举条目(
                基底,条目,条目.能力.事实,自身.路由最大令牌)))
        提供标识=set()
        for 模型 in 提供:
            提供标识.add(模型['id'])
        列出标识=set()
        for 条目 in 自身.列出:#全部列出 id，含被拒绝的
            列出标识.add(条目.标识)
        for 标识 in 自身.覆盖:
            if 标识 not in 列出标识 and 标识 not in 支持表:
                自身.覆盖错误.append(
                    'modelOverrides 点名了 "'+标识+'"，账号列表和内置目录都没有它')
        其余=[]
        for 模型 in 自身.支持:
            if 模型['id'] not in 提供标识:
                其余.append(自身.叠上覆盖(模型))#仍参与请求解析
        解析结果=适配器选项工具.解析适配器选项({'models':提供+其余})['models']
        return 账号目录结果(
            tuple(解析结果[:len(提供)]),tuple(解析结果),tuple(拒绝),
            tuple(自身.问题),tuple(自身.覆盖错误))#提供的是解析结果的前缀

    def 判定版本门(自身,条目:列举条目,已知:bool)->版本门拒绝|None:
        '没有最低版本时，只有本构建认识的模型才提供；读不了的要求记入问题'
        要求=条目.要求
        if isinstance(要求,无客户端要求):
            return None if 已知 else 版本不受支持()
        if isinstance(要求,需最低客户端版本):
            if 语义版本工具.整理写法(要求.版本) is None:
                自身.问题.append('模型 "'+条目.标识+'" 声明了无法读取的客户端要求')
                return 版本不受支持()
            if 语义版本工具.不低于(自身.客户端版本,要求.版本):
                return None#提供，即使内置目录没有
            return 需升级客户端(要求.版本)
        if isinstance(要求,客户端要求无法读取):
            自身.问题.append('模型 "'+条目.标识+'" 声明了无法读取的客户端要求')
            return 版本不受支持()
        raise ValueError('账号目录出现了未知的客户端要求：'+repr(要求))

    def 叠上覆盖(自身,模型:dict)->dict:
        '覆盖让适配器选项校验失败时保持原模型'
        覆盖=自身.覆盖[模型['id']] if 模型['id'] in 自身.覆盖 else None
        if 覆盖 is None:
            return 模型
        候选=目录叠加工具.叠一层字段(模型,覆盖)
        try:#跨字段规则
            适配器选项工具.解析适配器选项({'models':[候选]})#用图片能力占位之外的真实候选
        except Exception as 错误:
            自身.覆盖错误.append(
                'modelOverrides.'+模型['id']+' does not apply ('+str(错误)+')')
            return 模型
        return 候选

class 目录叠加工具:
    '把部署覆盖与列出事实叠到本构建的模型条目上。条目是适配器选项契约的驼峰字典'
    @staticmethod
    def 叠一层字段(模型:dict,层:dict)->dict:
        '文本结果丢掉它继承来的、且这一层没有声明的图片限额'
        合并=dict(模型)
        合并.update(层)
        模态=合并['inputModalities'] if 'inputModalities' in 合并 else None
        if 模态 is None or 'image' not in 模态:
            if 'imagePixelBudget' not in 层:
                合并.pop('imagePixelBudget',None)
            if 'imageTargetBytes' not in 层:
                合并.pop('imageTargetBytes',None)
        return 合并

    @classmethod
    def 叠加列举条目(类,基底:dict,条目:列举条目,事实:能力事实,路由最大令牌:object)->dict:
        'leading-only 去掉基底的系统提示更新；in-history 才写回'
        if 事实.系统提示更新=='leading-only':
            基底=dict(基底)#不要改调用方的原件
            基底.pop('systemPromptUpdate',None)
        层={}
        if 条目.名称 is not None:
            层['name']=条目.名称
        if 事实.上下文窗口 is not None:
            层['contextWindow']=事实.上下文窗口
        if 事实.最大输出令牌 is not None:
            层['maxTokens']=min(路由最大令牌,事实.最大输出令牌)#路由上限再封一次
        if 事实.系统提示更新=='in-history':
            层['systemPromptUpdate']='in-history'
        层['inputModalities']=list(事实.输入模态)
        return 类.叠一层字段(基底,层)
