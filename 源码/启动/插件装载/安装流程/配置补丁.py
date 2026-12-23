'配置档补丁的读取与调和'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import copy
from ....基础设施.通用工具 import 紧凑json编码
from ...app启动 import 加载配置目录,加载可选补丁,未激活条目,激活诊断,应用数据补丁
from ...app启动 import 配置补丁路径
from ..异常 import 注册表错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[]

def 展平配置行(配置行表:list)->list:
    '只展平配置档补丁组合器可寻址的组'
    结果=[]
    for 配置行 in 配置行表:
        结果.append(配置行)
        if 配置行.get('group') and isinstance(配置行.get('config'),list):
            结果.extend(展平配置行(配置行['config']))
    return 结果

def 读取配置补丁(二进制名:str,配置档:dict,初始配置:dict|None=None)->list:
    '读当前组合包与用户层并叠启动时 overlay'
    if 初始配置 is not None:
        配置=初始配置
    else:
        配置=加载配置目录(二进制名,配置档['dir'],配置档['installAnchor'],{'userLayer':False})
    层补丁=[]
    for 配置层 in 配置.get('layers') or []:
        层补丁.extend(配置层.get('patches') or [])
    用户补丁=配置.get('patches') if 初始配置 is not None else (加载可选补丁(二进制名,配置档['patchPath']) or [])
    主目录补丁=加载可选补丁(二进制名,配置补丁路径(配置档['home'])) or []#主目录层，yml 或同名 json
    补丁=copy.deepcopy(层补丁+用户补丁+主目录补丁+list(配置档.get('overlays') or []))#脱离来源，避免改到已加载配置
    return 补丁

def 调和配置补丁(根上下文:上下文,补丁:list,二进制名:str,必需编号:list|None=None)->list:
    '应用一整代补丁并等待 Loader 激活诊断'
    #应用前记下已有失败和纤程，用来区分这次新引入的
    if 必需编号 is None:
        必需编号=[]
    先前失败=[]
    for 失败 in 未激活条目(根上下文):
        纤程=失败['entry'].纤程
        先前失败.append({
            'entry':失败['entry'],
            'diagnostic':失败['diagnostic'],
            'fiber':纤程,
            'options':紧凑json编码(失败['entry'].选项),
        })
    先前纤程=[]
    for 配置 in 根上下文.loader.列出插件配置():
        if 配置.纤程 is not None:
            先前纤程.append({'fiber':配置.纤程,'failed':配置.纤程.状态 in (3,4)})#FAILED/DISPOSED
    应用数据补丁(根上下文,补丁,二进制名)
    #等旧纤程和整棵树；先前未失败的纤程这次抛了才记下来
    拒绝原因=[]
    for 先前项 in 先前纤程:
        try:
            先前项['fiber'].等待()
        except Exception as 错误:
            if not 先前项['failed']:
                拒绝原因.append(错误)
    根上下文.loader.等待()
    失败=未激活条目(根上下文)
    引入=[]
    for 失败项 in 失败:
        编号=失败项['entry'].选项.get('id')
        必需=编号 in 必需编号
        旧同=False
        for 先前 in 先前失败:
            if (先前['entry'] is 失败项['entry'] and 先前['fiber'] is 失败项['entry'].纤程
                    and 先前['options']==紧凑json编码(失败项['entry'].选项)
                    and 先前['diagnostic']==失败项['diagnostic']):
                旧同=True
                break
        if 必需 or not 旧同:
            引入.append(失败项)
    #新失败或这次必需的失败才拒绝；其余诊断当警告返回
    if len(引入)>0:
        raise 注册表错误(激活诊断(二进制名,'warning',引入).rstrip())#与上游 activationDiagnostic 字面一致
    if len(拒绝原因)>0:
        raise 拒绝原因[0]
    return [失败项['diagnostic'] for 失败项 in 失败]
