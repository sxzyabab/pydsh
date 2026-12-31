'经一次包路由登记解析出的发行版元数据'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy import importlib.metadata as 元数据
lazy from dataclasses import dataclass as 数据类
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....依赖.cordis import 服务
lazy from .包路由 import 裸包名,安装包路由,登记工作线程路由
lazy from .插件展示信息 import 读取插件展示信息
lazy from ..配置档.模块回退 import 创建配置解析世代,venv模块目录,配置档venv,原生包目录
lazy from ..配置档.补丁层 import 加载配置目录
lazy from ..异常 import 启动错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['插件包表','读包']#仅中文公开名

@数据类(frozen=True)
class 包记录:
    '一个发行版目录上的元数据。交给别的包时按原键组回'
    名称:object
    版本:object
    目录:str
    清单路径:str
    清单:object

    def 组字典(自身)->dict:
        'manifestPath 等原键留给包外'
        return {
            'name':自身.名称,
            'version':自身.版本,
            'dir':自身.目录,
            'manifestPath':自身.清单路径,
            'manifest':自身.清单,
        }

def 读包(目录:str,回退名:str)->dict|None:
    '读发行版元数据收成包记录。回退名是导入名，发行名从元数据取'
    发行版=元数据.PathDistribution(目录)
    声明名=发行版.metadata['Name']
    版本=发行版.version
    清单={'name':声明名 if isinstance(声明名,str) else 回退名,'importName':回退名}
    if isinstance(版本,str):
        清单['version']=版本
    描述=发行版.metadata['Summary']
    if isinstance(描述,str):
        清单['description']=描述
    return 包记录(
        清单['name'],版本,目录,os.path.join(目录,'METADATA'),清单,
    ).组字典()

class 插件包表(服务):
    '一次配置进程内元数据消费方共用的包查找'

    def __init__(自身,上下文:上下文,配置:dict|None=None):
        '以 pluginPackages 登记；有世代则安装运行时解析'
        super().__init__(上下文,'pluginPackages')
        if 配置 is None:
            配置={}
        自身._行为=配置['behavior'] if 'behavior' in 配置 and 配置['behavior'] is not None else 'enforce'
        自身._包表={}
        自身._解析器=None
        自身._拆除工作线程=None
        自身._当前=None
        世代=配置.get('resolution',配置.get('generation'))
        if 世代 is None:#没有世代就只暴露原生查找
            return
        自身._当前=世代
        解析器=安装包路由(世代,自身._行为)
        自身._拆除工作线程=登记工作线程路由(世代,自身._行为)
        自身._解析器=解析器
        def 拆除解析():
            '拆除工作线程登记与解析器'
            if 自身._拆除工作线程 is not None:
                自身._拆除工作线程()
            解析器.拆除()
        上下文.副作用(拆除解析,'profile package resolution')#生命周期挂在拥有方上下文上

    def 替换(自身,世代:dict):
        '为本进程及随后创建的工作线程发布加性世代'
        if 自身._解析器 is None:
            raise 启动错误('plugin-packages: 运行时解析尚未安装')
        自身._解析器.替换(世代)
        自身._当前=世代
        自身._包表={}
        if 自身._拆除工作线程 is not None:
            自身._拆除工作线程()
        自身._拆除工作线程=登记工作线程路由(世代,自身._行为)

    def 刷新(自身):
        '用已安装解析表重算最新世代并发布'
        源=自身._当前.get('_source') if isinstance(自身._当前,dict) else None
        if not isinstance(源,dict) or not isinstance(源.get('installAnchor'),str):
            raise 启动错误('plugin-packages: 已安装的运行时解析不能重算')
        参数={'installAnchor':源['installAnchor']}
        if 源.get('home') is not None:
            参数['home']=源['home']
        if 源.get('profileDir') is not None:
            参数['profile']=加载配置目录('dsh',源['profileDir'],源['installAnchor'])
        自身.替换(创建配置解析世代(参数))

    def 元属于(自身,说明符:str,父网址:str)->dict|None:
        '读展示信息，不加载也不激活目标插件'
        return 读取插件展示信息(说明符,父网址)

    def 包属于(自身,说明符:str,父网址:str)->dict|None:
        '按说明符定位拥有该模块的包，不要求导出'
        包名=裸包名(说明符)
        if 包名 is None:
            return None
        if 自身._解析器 is None:
            目录=None
        else:
            目录=自身._解析器.包目录(说明符,父网址)
        if 目录 is None:
            return None
        键=紧凑json编码({'dir':目录,'name':包名})
        if 键 not in 自身._包表:
            自身._包表[键]=读包(目录,包名)
        return 自身._包表[键]
