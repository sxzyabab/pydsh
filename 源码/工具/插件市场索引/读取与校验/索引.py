'市场索引条目解析：声明表、插件元数据与整份索引校验'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import re#模块层编译一次
lazy from ....基础设施.通用工具 import 是否有限数
lazy from .字段 import 字段读取
lazy from .类型 import (
    市场声明,市场排序键声明,具名声明,排序键值,市场索引元数据,市场插件元数据,
    市场插件,市场索引,
)
lazy from ..网址 import 网址规则
lazy from ..版本 import 版本规则

__all__=('索引解析',)

包名=re.compile(r'^(?:[A-Za-z0-9][A-Za-z0-9._-]*)\Z',re.ASCII)
包名最大长度=200#PyPI 发行名上限

class 索引解析:
    '市场索引的条目解析：声明表、插件元数据与整份索引校验'

    @staticmethod
    def 声明表(值:object,路径:str,读取:可调用)->tuple:
        '把对象读成具名声明表。空 id 非法'
        结果=[]
        for 标识,成员 in 字段读取.获取对象(值,路径).items():
            if 标识=='':
                字段读取.失败(路径,'must not declare an empty id')
            结果.append(具名声明(标识,读取(字段读取.获取对象(成员,路径+'.'+标识),路径+'.'+标识)))
        return tuple(结果)

    @staticmethod
    def 一条声明(对象:dict,路径:str)->市场声明:
        '读一条类别或标签声明'
        return 市场声明(字段读取.读局部文本(对象['title'] if 'title' in 对象 else None,路径+'.title'))

    @staticmethod
    def 排序键声明(对象:dict,路径:str)->市场排序键声明:
        '读一条排序键声明。方向只能是 asc 或 desc'
        方向=对象['order'] if 'order' in 对象 else None
        if 方向!='asc' and 方向!='desc':
            字段读取.失败(路径+'.order','must be "asc" or "desc"')
        return 市场排序键声明(字段读取.读局部文本(对象['title'] if 'title' in 对象 else None,路径+'.title'),方向)

    @classmethod
    def 索引元数据(类,对象:dict,路径:str)->市场索引元数据:
        '读索引级声明。分组键缺席时填空表，显式 null 仍按对象校验失败'
        类别=() if 'categories' not in 对象 else 类.声明表(对象['categories'],路径+'.categories',类.一条声明)
        标签=() if 'labels' not in 对象 else 类.声明表(对象['labels'],路径+'.labels',类.一条声明)
        排序键=() if 'sortKeys' not in 对象 else 类.声明表(对象['sortKeys'],路径+'.sortKeys',类.排序键声明)
        return 市场索引元数据(类别,标签,排序键)

    @staticmethod
    def 已声明标识(值:object,路径:str,已声明:object)->str:
        '读一个已声明的 id。未声明的 id 按 JSON 字符串写进规则'
        标识=字段读取.获取字符串(值,路径)
        if 标识 not in 已声明:
            字段读取.失败(路径,'references undeclared id '+json.dumps(标识,ensure_ascii=False))
        return 标识

    @staticmethod
    def 读关键词(值:object,路径:str)->tuple:
        '读字符串数组，保留顺序、重复和空串'
        if type(值) is not list:
            字段读取.失败(路径,'must be an array')
        结果=[]
        for 序号,词 in enumerate(值):
            if not isinstance(词,str):
                字段读取.失败(路径+'['+str(序号)+']','must be a string')
            结果.append(词)
        return tuple(结果)

    @classmethod
    def 插件元数据(类,对象:dict,路径:str,索引:市场索引元数据)->市场插件元数据:
        '读一个插件的市场值。缺席的关键词、标签和排序键填空，显式 null 仍按类型失败'
        类别标识集=frozenset(项.标识 for 项 in 索引.类别)
        标签标识集=frozenset(项.标识 for 项 in 索引.标签)
        排序键标识集=frozenset(项.标识 for 项 in 索引.排序键)

        #类别只允许一个已声明 id
        类别=None
        if 'category' in 对象:
            类别=类.已声明标识(对象['category'],路径+'.category',类别标识集)

        关键词=() if 'keywords' not in 对象 else 类.读关键词(对象['keywords'],路径+'.keywords')

        #标签逐个校验已声明，整表不许重复
        标签=()
        if 'labels' in 对象:
            if type(对象['labels']) is not list:
                字段读取.失败(路径+'.labels','must be an array')
            标签表=[]
            for 序号,成员 in enumerate(对象['labels']):
                标签表.append(类.已声明标识(成员,路径+'.labels['+str(序号)+']',标签标识集))
            if len(set(标签表))!=len(标签表):
                字段读取.失败(路径+'.labels','must not repeat a label')
            标签=tuple(标签表)

        #排序键逐个校验已声明，值是有限数
        排序键=()
        if 'sortKeys' in 对象:
            值表=[]
            for 标识,排序值 in 字段读取.获取对象(对象['sortKeys'],路径+'.sortKeys').items():
                类.已声明标识(标识,路径+'.sortKeys.'+标识,排序键标识集)
                if not 是否有限数(排序值):
                    字段读取.失败(路径+'.sortKeys.'+标识,'must be a finite number')
                值表.append(排序键值(标识,排序值))
            排序键=tuple(值表)

        return 市场插件元数据(类别,关键词,标签,排序键)

    @classmethod
    def 读插件(类,值:object,路径:str,索引:市场索引元数据,索引链接:str)->市场插件:
        '读一个插件。丢掉格式未定义的成员'
        对象=字段读取.获取对象(值,路径)
        名称=字段读取.获取字符串(对象['name'] if 'name' in 对象 else None,路径+'.name')
        if len(名称)>包名最大长度 or 包名.fullmatch(名称) is None:
            字段读取.失败(路径+'.name','must be a valid PyPI distribution name')

        #展示字段缺席就不收，由 转字典 决定它不出现在出口
        标题=None if 'title' not in 对象 else 字段读取.读局部文本(对象['title'],路径+'.title')
        简介=None if 'description' not in 对象 else 字段读取.读局部文本(对象['description'],路径+'.description')
        图标=None if 'icon' not in 对象 else 网址规则.图标(对象['icon'],路径+'.icon',索引链接)
        作者=None if 'author' not in 对象 else 字段读取.获取字符串(对象['author'],路径+'.author')
        主页=None if 'homepage' not in 对象 else 网址规则.主页网址(对象['homepage'],路径+'.homepage')
        仓库=None if 'repository' not in 对象 else 网址规则.读仓库(对象['repository'],路径+'.repository')

        #metadata 可以缺席，缺席按空表；versions 交给版本表，由它拒绝空数组和乱序
        元数据对象={} if 'metadata' not in 对象 else 字段读取.获取对象(对象['metadata'],路径+'.metadata')
        版本值=对象['versions'] if 'versions' in 对象 else None
        return 市场插件(
            名称,标题,简介,图标,作者,主页,仓库,
            类.插件元数据(元数据对象,路径+'.metadata',索引),
            版本规则.版本表(版本值,路径+'.versions'),
        )

    @classmethod
    def 解析市场索引(类,值:object,索引网址:str)->dict:
        """校验解析后的格式 1 索引。格式未定义的成员忽略并丢掉。
        缺席的元数据分组和列表填空，每个插件的版本按 SemVer 优先级降序，相对图标换成绝对网址。
        第一条被违反的规则抛市场索引错误。出口是完整驼峰键索引，包外按原键名读"""
        try:
            基址=网址规则.解析绝对(索引网址)
        except ValueError:
            字段读取.失败('$','index URL '+json.dumps(索引网址,ensure_ascii=False)+' must be an absolute URL')
        对象=字段读取.获取对象(值,'$')
        格式=对象['format'] if 'format' in 对象 else None
        if isinstance(格式,bool) or 格式!=1:
            字段读取.失败('$.format','must be 1')
        元数据对象={} if 'metadata' not in 对象 else 字段读取.获取对象(对象['metadata'],'$.metadata')
        元数据=类.索引元数据(元数据对象,'$.metadata')
        插件值=对象['plugins'] if 'plugins' in 对象 else None
        if type(插件值) is not list:
            字段读取.失败('$.plugins','must be an array')

        #包名按输入位置查重，插件仍保持索引里的先后
        名称集=set()
        插件表=[]
        for 序号,条目 in enumerate(插件值):
            位于='$.plugins['+str(序号)+']'
            已解析=类.读插件(条目,位于,元数据,基址.规范链接)
            if 已解析.名称 in 名称集:
                字段读取.失败(位于+'.name','duplicates '+已解析.名称)
            名称集.add(已解析.名称)
            插件表.append(已解析)

        标题=字段读取.读局部文本(对象['title'] if 'title' in 对象 else None,'$.title')
        简介=None if 'description' not in 对象 else 字段读取.读局部文本(对象['description'],'$.description')
        return 市场索引(标题,简介,元数据,tuple(插件表)).转字典()
