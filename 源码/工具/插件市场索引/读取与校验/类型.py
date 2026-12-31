'校验后的插件市场索引记录。索引载荷是外部 JSON，这些类只活在本包进程内，出口由 转字典 交回驼峰键'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .字段 import 单语局部文本,多语局部文本

__all__=[
    '市场声明','市场排序键声明','市场索引元数据','市场插件元数据',
    '市场仓库','市场PyPI来源','市场git来源','市场来源','市场引擎','市场版本','市场插件','市场索引',
]

################################ 索引级声明 ################################
@数据类(frozen=True)
class 市场声明:
    '市场声明的类别或标签：不透明 id 的展示标题'
    标题:单语局部文本|多语局部文本

    def 转字典(自身)->dict:
        '写回索引的驼峰键'
        return {'title':自身.标题.转字典()}


@数据类(frozen=True)
class 市场排序键声明:
    '市场声明的排序键：展示标题与初始方向'
    标题:单语局部文本|多语局部文本
    方向:str

    def 转字典(自身)->dict:
        '写回索引的驼峰键'
        return {'title':自身.标题.转字典(),'order':自身.方向}


@数据类(frozen=True)
class 具名声明:
    '声明表的一项：不透明 id 与它对应的声明'
    标识:str
    声明:市场声明|市场排序键声明


@数据类(frozen=True)
class 排序键值:
    '一个插件在某条排序键上的取值'
    标识:str
    值:int|float


@数据类(frozen=True)
class 市场索引元数据:
    '市场定义的声明；缺席的分组是空表。表项保持索引里写下的先后'
    类别:tuple#具名声明
    标签:tuple#具名声明
    排序键:tuple#具名声明

    def 转字典(自身)->dict:
        '写回索引的驼峰键'
        return {
            'categories':{项.标识:项.声明.转字典() for 项 in 自身.类别},
            'labels':{项.标识:项.声明.转字典() for 项 in 自身.标签},
            'sortKeys':{项.标识:项.声明.转字典() for 项 in 自身.排序键},
        }

################################ 插件的市场值 ################################
@数据类(frozen=True)
class 市场插件元数据:
    '一个插件的市场定义值；类别、标签与排序键 id 必须已在索引中声明'
    类别:str|None
    关键词:tuple#str
    标签:tuple#str
    排序键:tuple#排序键值

    def 转字典(自身)->dict:
        '写回索引的驼峰键。缺席的类别不写'
        结果={}
        if 自身.类别 is not None:
            结果['category']=自身.类别
        结果['keywords']=list(自身.关键词)
        结果['labels']=list(自身.标签)
        结果['sortKeys']={项.标识:项.值 for 项 in 自身.排序键}
        return 结果

################################ 仓库与来源 ################################
@数据类(frozen=True)
class 市场仓库:
    '插件源码的发布位置；只用于展示，从不是安装来源'
    网址:str
    目录:str|None

    def 转字典(自身)->dict:
        '写回索引的驼峰键。缺席的目录不写'
        结果={'url':自身.网址}
        if 自身.目录 is not None:
            结果['directory']=自身.目录
        return 结果


@数据类(frozen=True)
class 市场PyPI来源:
    '从 PyPI 索引安装的一个精确版本'
    注册表:str|None

    def 转字典(自身)->dict:
        '写回索引的驼峰键。缺席的注册表不写'
        结果={'type':'pypi'}
        if 自身.注册表 is not None:
            结果['registry']=自身.注册表
        return 结果


@数据类(frozen=True)
class 市场git来源:
    '从 Git 提交安装的一个精确版本'
    网址:str
    提交:str
    包目录:str|None

    def 转字典(自身)->dict:
        '写回索引的驼峰键。缺席的包目录不写'
        结果={'type':'git','url':自身.网址,'commit':自身.提交}
        if 自身.包目录 is not None:
            结果['path']=自身.包目录
        return 结果

市场来源=市场PyPI来源|市场git来源


@数据类(frozen=True)
class 市场引擎:
    '一个版本的运行时要求。dsh 为空表示任意 DSH 版本'
    dsh:str|None

    def 转字典(自身)->dict:
        '写回索引的驼峰键。没有 dsh 就是空对象'
        if 自身.dsh is None:
            return {}
        return {'dsh':自身.dsh}

################################ 版本与插件 ################################
@数据类(frozen=True)
class 市场版本:
    '插件的一个可安装版本'
    版本号:str
    发布时间戳:int
    来源:市场来源
    引擎:市场引擎

    def 转字典(自身)->dict:
        '写回索引的驼峰键'
        return {
            'version':自身.版本号,
            'publishTimestamp':自身.发布时间戳,
            'source':自身.来源.转字典(),
            'engines':自身.引擎.转字典(),
        }


@数据类(frozen=True)
class 市场插件:
    '一个可安装组合包及其列出的版本'
    名称:str
    标题:单语局部文本|多语局部文本|None
    简介:单语局部文本|多语局部文本|None
    图标:str|None
    作者:str|None
    主页:str|None
    仓库:市场仓库|None
    元数据:市场插件元数据
    版本表:tuple#市场版本，按 SemVer 优先级降序

    def 转字典(自身)->dict:
        '写回索引的驼峰键。展示字段缺席就不出现，不补空串或空对象'
        结果={'name':自身.名称}
        if 自身.标题 is not None:
            结果['title']=自身.标题.转字典()
        if 自身.简介 is not None:
            结果['description']=自身.简介.转字典()
        if 自身.图标 is not None:
            结果['icon']=自身.图标
        if 自身.作者 is not None:
            结果['author']=自身.作者
        if 自身.主页 is not None:
            结果['homepage']=自身.主页
        if 自身.仓库 is not None:
            结果['repository']=自身.仓库.转字典()
        结果['metadata']=自身.元数据.转字典()
        结果['versions']=[版本.转字典() for 版本 in 自身.版本表]
        return 结果

################################ 整份索引 ################################
@数据类(frozen=True)
class 市场索引:
    '一份校验过的格式 1 索引；格式未定义的成员已丢掉'
    标题:单语局部文本|多语局部文本
    简介:单语局部文本|多语局部文本|None
    元数据:市场索引元数据
    插件表:tuple#市场插件，保持索引里的先后

    def 转字典(自身)->dict:
        '写回索引的驼峰键。格式恒为 1，缺席的简介不写'
        结果={'format':1,'title':自身.标题.转字典()}
        if 自身.简介 is not None:
            结果['description']=自身.简介.转字典()
        结果['metadata']=自身.元数据.转字典()
        结果['plugins']=[插件.转字典() for 插件 in 自身.插件表]
        return 结果
