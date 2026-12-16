'账号目录：版本门、本构建的模型知识，以及部署覆盖。版本门决定列出的模型给不给，覆盖是部署叠到本构建模型上的字段'
import re#语义化版本
from dataclasses import dataclass as 数据类
from ..llm_deepseek import 解析适配器选项#覆盖与目录校验

__all__=('解析账号目录','版本门拒绝','账号目录结果')#仅中文公开名

@数据类(frozen=True)
class 版本门拒绝:
    '版本门不提供这条列出的模型'
    种类:str
    要求版本:str=None

@数据类(frozen=True)
class 账号目录结果:
    '提供的模型、请求解析、拒绝与诊断'
    提供:list
    解析:list
    拒绝:dict
    问题:list
    覆盖错误:list

预发布段=r'(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)'#一段预发布，不允许前导零
版本表达式=re.compile(#完整 major.minor.patch，可选 v 与构建元数据
    r'^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)'
    r'(?:-('+预发布段+r'(?:\.'+预发布段+r')*))?'
    r'(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$'
)#第 4 组是预发布，第 5 组是构建元数据

def 解析版本(文本):
    '非法或带前导零的版本返回空。接受可选 v 前缀。插件市场的拆版本不接受 v 前缀，先行段保持一整段，数字标识允许前导零'
    if type(文本) is not str:
        return None
    匹配=版本表达式.fullmatch(文本)
    if 匹配 is None:
        return None
    预发=匹配.group(4)
    return (int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),None if 预发 is None else 预发.split('.'))

def 整理版本写法(文本):#semver.valid
    '合法时返回非空；比较不使用这个字符串'
    if 解析版本(文本) is None:
        return None
    if len(文本)>0 and 文本[0] in ('v','V'):
        return 文本[1:]
    return 文本

def 比较标识(左标识,右标识):#预发布的一段
    '数字按数值，数字小于非数字，其余按字典序'
    左数=左标识.isdigit()
    右数=右标识.isdigit()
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

def 版本不低于(当前,要求):#semver.gte
    '任一方非法则抛 TypeError。无预发布大于同号的预发布。这是大于等于。插件市场的版本更大是严格大于，非法版本返回假而不是抛错'
    当前部分=解析版本(当前)
    要求部分=解析版本(要求)
    if 当前部分 is None or 要求部分 is None:
        raise TypeError('版本号无效')
    下标=0
    while 下标<3:
        if 当前部分[下标]!=要求部分[下标]:
            return 当前部分[下标]>要求部分[下标]
        下标+=1
    左预=当前部分[3]
    右预=要求部分[3]
    if 左预 is None and 右预 is None:
        return True
    if 左预 is None:
        return True
    if 右预 is None:
        return False
    长度=len(左预) if len(左预)<len(右预) else len(右预)
    下标=0
    while 下标<长度:
        标识差=比较标识(左预[下标],右预[下标])
        if 标识差!=0:
            return 标识差>0
        下标+=1
    return len(左预)>=len(右预)#公共前缀相同时更长的更大

def 叠一层字段(模型,层):
    '文本结果丢掉它继承来的、且这一层没有声明的图片限额'
    合并=dict(模型)
    合并.update(层)
    模态=合并['inputModalities'] if 'inputModalities' in 合并 else None
    if 模态 is None or 'image' not in 模态:
        if 'imagePixelBudget' not in 层:
            合并.pop('imagePixelBudget',None)
        if 'imageMaxBytes' not in 层:
            合并.pop('imageMaxBytes',None)
    return 合并

def 叠加列举条目(基底,条目,事实,路由最大令牌):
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
    return 叠一层字段(基底,层)

def 判定版本门(条目,已知,客户端版本,问题):#网络之前拒绝
    '没有最低版本时，只有本构建认识的模型才提供；读不了的要求记入问题'
    要求=条目.要求
    种类=要求.种类
    if 种类=='none':
        if 已知:
            return None
        return 版本门拒绝('unsupported')
    if 种类=='min-version':
        if 整理版本写法(要求.版本) is not None:
            if 版本不低于(客户端版本,要求.版本):
                return None#提供，即使内置目录没有
            return 版本门拒绝('upgrade-required',要求.版本)
    elif 种类!='invalid':#列举只产生这三种
        raise ValueError('模型目录返回了未知的列出要求：'+repr(要求))
    问题.append('模型 "'+条目.标识+'" 声明了无法读取的客户端要求')
    return 版本门拒绝('unsupported')

def 解析账号目录(输入):
    """解析账号目录。声明了最低客户端版本就由它决定列出的模型是否可用；没有时只提供本构建支持的模型，其余列出的模型保持隐藏。
    输入含 listing、supported、overrides、routeMaxTokens、clientVersion。
    返回提供的模型、请求解析条目、拒绝与诊断
    """
    支持表={}
    for 模型 in 输入['supported']:
        支持表[模型['id']]=模型
    问题=[]
    覆盖错误=[]
    def 叠上覆盖(模型):
        '覆盖让适配器选项校验失败时保持原模型'
        覆盖=输入['overrides'][模型['id']] if 模型['id'] in 输入['overrides'] else None
        if 覆盖 is None:
            return 模型
        候选=叠一层字段(模型,覆盖)
        try:#跨字段规则
            解析适配器选项({'models':[候选]})#用图片能力占位之外的真实候选
        except Exception as 错误:
            覆盖错误.append('modelOverrides.'+模型['id']+' does not apply ('+str(错误)+')')
            return 模型
        return 候选
    if 输入['listing'] is None:#还没有成功的列出
        解析结果=解析适配器选项({'models':[叠上覆盖(模型) for 模型 in 输入['supported']]})['models']
        return 账号目录结果(解析结果,解析结果,{},问题,覆盖错误)#提供与解析是同一份
    提供=[]
    拒绝={}
    for 条目 in 输入['listing']:
        拒绝项=判定版本门(条目,条目.标识 in 支持表,输入['clientVersion'],问题)
        if 拒绝项 is not None:
            拒绝[条目.标识]=拒绝项
            continue
        if not 条目.能力.可用:
            问题.append('模型 "'+条目.标识+'" '+条目.能力.原因)
            拒绝[条目.标识]=版本门拒绝('unsupported')
            continue
        基底=支持表[条目.标识] if 条目.标识 in 支持表 else {'id':条目.标识}#没有内置知识时只留 id
        提供.append(叠上覆盖(叠加列举条目(基底,条目,条目.能力.事实,输入['routeMaxTokens'])))
    提供标识=set()
    for 模型 in 提供:
        提供标识.add(模型['id'])
    列出标识=set()
    for 条目 in 输入['listing']:#全部列出 id，含被拒绝的
        列出标识.add(条目.标识)
    for 标识 in 输入['overrides']:
        if 标识 not in 列出标识 and 标识 not in 支持表:
            覆盖错误.append('modelOverrides 点名了 "'+标识+'"，账号列表和内置目录都没有它')
    其余=[]
    for 模型 in 输入['supported']:
        if 模型['id'] not in 提供标识:
            其余.append(叠上覆盖(模型))#仍参与请求解析
    合并=list(提供)
    合并.extend(其余)
    解析结果=解析适配器选项({'models':合并})['models']
    return 账号目录结果(解析结果[:len(提供)],解析结果,拒绝,问题,覆盖错误)#提供的是解析结果的前缀
