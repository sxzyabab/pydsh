'市场索引条目解析：声明表、插件元数据与整份索引校验'
import json
import math
import re#模块层编译一次
from ..网址 import 主页网址,图标,读仓库,解析绝对
from ..版本 import 版本表
from .字段 import 失败,获取对象,获取字符串,可选,未提供,读局部文本

__all__=('解析市场索引',)

包名=re.compile(r'^(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*\Z',re.ASCII)
包名最大长度=214#npm 包名上限

def 声明表(值,路径,读取):
    '把对象读成 id 到声明的表。空 id 非法'
    结果={}
    for 标识,成员 in 获取对象(值,路径).items():
        if 标识=='':
            失败(路径,'must not declare an empty id')
        结果[标识]=读取(获取对象(成员,路径+'.'+标识),路径+'.'+标识)
    return 结果

def 一条声明(对象,路径):
    '读一条类别或标签声明'
    标题=对象['title'] if 'title' in 对象 else 未提供
    return {'title':读局部文本(标题,路径+'.title')}

def 排序键声明(对象,路径):
    '读一条排序键声明。方向只能是 asc 或 desc'
    if 对象.get('order')!='asc' and 对象.get('order')!='desc':
        失败(路径+'.order','must be "asc" or "desc"')
    标题=对象['title'] if 'title' in 对象 else 未提供
    return {'title':读局部文本(标题,路径+'.title'),'order':对象['order']}

def 索引元数据(值,路径):
    '读索引级声明。缺席的分组填空表'
    对象={} if 值 is 未提供 else 获取对象(值,路径)

    def 读类别声明(成员,位于):
        '把成员读成类别声明表'
        return 声明表(成员,位于,一条声明)

    def 读标签声明(成员,位于):
        '把成员读成标签声明表'
        return 声明表(成员,位于,一条声明)

    def 读排序声明(成员,位于):
        '把成员读成排序键声明表'
        return 声明表(成员,位于,排序键声明)

    类别=可选(对象,'categories',路径,读类别声明)
    标签=可选(对象,'labels',路径,读标签声明)
    排序键=可选(对象,'sortKeys',路径,读排序声明)
    return {
        'categories':{} if 类别 is 未提供 else 类别,
        'labels':{} if 标签 is 未提供 else 标签,
        'sortKeys':{} if 排序键 is 未提供 else 排序键,
    }

def 已声明标识(值,路径,已声明):
    '读一个已声明的 id。未声明的 id 按 JSON 字符串写进规则'
    标识=获取字符串(值,路径)
    if 标识 not in 已声明:
        失败(路径,'references undeclared id '+json.dumps(标识,ensure_ascii=False))
    return 标识

def 是有限数(值):
    '是有限数。布尔不是数'
    if isinstance(值,bool) or not isinstance(值,(int,float)):
        return False
    return math.isfinite(值)

def 插件元数据(值,路径,索引):
    '读一个插件的市场值。缺席的关键词、标签和排序键填空'
    对象={} if 值 is 未提供 else 获取对象(值,路径)

    def 读类别(成员,位于):
        '读已声明的类别 id'
        return 已声明标识(成员,位于,索引['categories'])

    def 读关键词(成员,位于):
        '读字符串数组，保留顺序、重复和空串'
        if type(成员) is not list:
            失败(位于,'must be an array')
        结果=[]
        for 序号,词 in enumerate(成员):
            if not isinstance(词,str):
                失败(位于+'['+str(序号)+']','must be a string')
            结果.append(词)
        return 结果

    def 读标签(成员,位于):
        '读已声明且不重复的标签 id'
        if type(成员) is not list:
            失败(位于,'must be an array')
        标识表=[]
        for 序号,标签 in enumerate(成员):
            标识表.append(已声明标识(标签,位于+'['+str(序号)+']',索引['labels']))
        if len(set(标识表))!=len(标识表):
            失败(位于,'must not repeat a label')
        return 标识表

    def 读排序值(成员,位于):
        '读已声明排序键上的有限数'
        值表={}
        for 标识,排序值 in 获取对象(成员,位于).items():
            已声明标识(标识,位于+'.'+标识,索引['sortKeys'])
            if not 是有限数(排序值):
                失败(位于+'.'+标识,'must be a finite number')
            值表[标识]=排序值
        return 值表

    类别=可选(对象,'category',路径,读类别)
    关键词=可选(对象,'keywords',路径,读关键词)
    标签=可选(对象,'labels',路径,读标签)
    排序键=可选(对象,'sortKeys',路径,读排序值)
    结果={}
    if 类别 is not 未提供:
        结果['category']=类别
    结果['keywords']=[] if 关键词 is 未提供 else 关键词
    结果['labels']=[] if 标签 is 未提供 else 标签
    结果['sortKeys']={} if 排序键 is 未提供 else 排序键
    return 结果

def 读插件(值,路径,索引,索引链接):
    '读一个插件。丢掉格式未定义的成员'
    对象=获取对象(值,路径)
    名称=获取字符串(对象['name'] if 'name' in 对象 else 未提供,路径+'.name')
    if len(名称)>包名最大长度 or 包名.fullmatch(名称) is None:
        失败(路径+'.name','must be a valid npm package name')
    标题=可选(对象,'title',路径,读局部文本)
    简介=可选(对象,'description',路径,读局部文本)
    def 读图标(成员,位于):
        '把图标相对索引网址解析'
        return 图标(成员,位于,索引链接)
    图标值=可选(对象,'icon',路径,读图标)
    作者=可选(对象,'author',路径,获取字符串)
    主页=可选(对象,'homepage',路径,主页网址)
    仓库=可选(对象,'repository',路径,读仓库)
    结果={'name':名称}
    #展示字段缺席就不出现，不补空串或空对象
    if 标题 is not 未提供:
        结果['title']=标题
    if 简介 is not 未提供:
        结果['description']=简介
    if 图标值 is not 未提供:
        结果['icon']=图标值
    if 作者 is not 未提供:
        结果['author']=作者
    if 主页 is not 未提供:
        结果['homepage']=主页
    if 仓库 is not 未提供:
        结果['repository']=仓库

    #metadata 可以缺席；versions 交给版本表，由它拒绝空数组和乱序
    元数据值=对象['metadata'] if 'metadata' in 对象 else 未提供
    结果['metadata']=插件元数据(元数据值,路径+'.metadata',索引)
    版本值=对象['versions'] if 'versions' in 对象 else 未提供
    结果['versions']=版本表(版本值,路径+'.versions')
    return 结果

def 解析市场索引(值,索引网址):
    """校验解析后的格式 1 索引。格式未定义的成员忽略并丢掉。
    缺席的元数据分组和列表填空，每个插件的版本按 SemVer 优先级降序，相对图标换成绝对网址。
    第一条被违反的规则抛市场索引错误"""
    try:
        基址=解析绝对(索引网址)
    except ValueError:
        失败('$','index URL '+json.dumps(索引网址,ensure_ascii=False)+' must be an absolute URL')
    对象=获取对象(值,'$')
    格式=对象['format'] if 'format' in 对象 else 未提供
    if isinstance(格式,bool) or 格式!=1:
        失败('$.format','must be 1')
    元数据值=对象['metadata'] if 'metadata' in 对象 else 未提供
    元数据=索引元数据(元数据值,'$.metadata')
    插件值=对象['plugins'] if 'plugins' in 对象 else 未提供
    if type(插件值) is not list:
        失败('$.plugins','must be an array')
    #包名按输入位置查重，插件仍保持索引里的先后
    名称集=set()
    插件表=[]
    for 序号,条目 in enumerate(插件值):
        位于='$.plugins['+str(序号)+']'
        已解析=读插件(条目,位于,元数据,基址['href'])
        if 已解析['name'] in 名称集:
            失败(位于+'.name','duplicates '+已解析['name'])
        名称集.add(已解析['name'])
        插件表.append(已解析)
    标题=读局部文本(对象['title'] if 'title' in 对象 else 未提供,'$.title')
    简介=可选(对象,'description','$',读局部文本)
    结果={'format':1,'title':标题}
    if 简介 is not 未提供:
        结果['description']=简介
    结果['metadata']=元数据
    结果['plugins']=插件表
    return 结果
