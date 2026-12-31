'发行版元数据是 pyproject.toml 与 entry point 的结构。字段名保持元数据原文'
lazy from typing import Literal,NotRequired,TypedDict

__all__=[
    '组合包清单','配置档清单','客户端清单',
    '引擎清单','清单','包清单',
]

#缺席的可选字段保持不出现，读取方不要补默认值

class 组合包清单(TypedDict):
    '组合包导出的配置层'
    patch:str#相对声明包根的补丁文件路径

class 配置档清单(TypedDict,total=False):
    '配置档目录声明的组合包合成'
    bundles:list#有序组合包层列表，使用已安装包名

class 客户端清单(TypedDict):
    '客户端模块与构建读取的客户端声明'
    platform:str#客户端平台标识；Web 消费方选 web
    inject:NotRequired[list]#信息性包名依赖，不是 Cordis 服务注入
    immediately:NotRequired[bool]#启动第一阶段登记屏障；缺席表示共享应用批次
    external:NotRequired[list]#基线之外的精确模块表请求；缺席表示仅基线 external

class 引擎清单(TypedDict,total=False):
    '`pyproject.toml` 下的运行时版本要求'
    pydsh:str#兼容的 pydsh 版本，PEP 440 范围
    python:str#兼容的 Python 版本

class 清单(TypedDict,total=False):
    '`[tool.pydsh]` 段；一包可声明多种角色'
    manifestVersion:Literal[1]#清单格式版本，独立于发行包与 Session 格式版本
    bundle:组合包清单#配置档启动器消费的组合包元数据
    profile:配置档清单#配置档启动器消费的配置档元数据
    client:客户端清单#客户端模块加载与构建元数据

class 包清单(TypedDict):
    '包身份与元数据。本地配置档读取方可接受部分声明'
    name:str#已发布 PyPI 发行名
    version:str#已发布版本
    description:NotRequired[str]#供发现与展示用的包摘要
    private:NotRequired[bool]#阻止发布
    dependencies:NotRequired[dict]#与本包一并安装的包
    requires:NotRequired[list]#PEP 508 依赖要求
    engines:NotRequired[引擎清单]#运行时要求
    dsh:NotRequired[清单]#pydsh 专用作者声明
