'条目页：返回、简介、详细介绍、版本和来源'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import a,button,code,dd,div,dl,dt,h4,li,p,section,span,ul
lazy from ...ui_基础界面组件 import 描边图标集,具名图标
lazy from ...ui_基础界面组件 import 按钮,只读标签
lazy from .呈现 import 可安装,条目标题,呈现版本,格式日期,显示声明,来源事实,取中文文本,索引标签
lazy from .发现浏览 import 图标边,市场图标,样式模块

__all__=['发现详情部分']


class 发现详情部分:
    '一个条目的详情页与版本行，全部按这一轮的数据算成描述'
    def 详情请求(自身,条目:dict,列表值:dict)->dict:
        '详细介绍这一读取的键。索引、包名、版本和是否 npm 合起来'
        版本=呈现版本(条目)
        return {
            'url':列表值.get('url'),'name':条目.get('name'),
            'version':版本.get('version'),
            'npm':(版本.get('source') or {}).get('type')=='npm',
        }

    def 详情标识(自身,条目:dict,列表值:dict)->str:
        '详情实例的标识。换索引、条目或版本都要换一份实例'
        请求=自身.详情请求(条目,列表值)
        return '|'.join(str(项) for 项 in (请求['url'],请求['name'],请求['version'],请求['npm']))

    def 详情块(自身,条目:dict,列表值:dict)->list:
        '返回、简介、详细介绍、版本和来源'
        # 返回屑、图标、标题和动作
        标题=条目标题(条目)
        版本=呈现版本(条目)
        日期=格式日期(版本.get('publishTimestamp') or 0,'long')
        图=市场图标(条目.get('icon'),图标边,自身.图标失败.get(条目.get('name')),自身.记图标失败(条目))
        主子=[div({'class':'titleRow','data-dsh-css':样式模块},
            h3({'class':'detailTitle','data-dsh-css':样式模块},标题),
            只读标签(语气='neutral',子=版本.get('version') or ''),
        )]
        if 标题!=条目.get('name'):
            主子.append(span({'class':'meta','data-dsh-css':样式模块},条目.get('name') or ''))
        头子=[span({'class':'icon','data-dsh-css':样式模块,'aria-hidden':'true'},图),
            div({'class':'main','data-dsh-css':样式模块},*主子)]
        头子.extend(自身.条目动作(条目,标题))
        块=[button({
            'type':'button',
            'class':'crumb',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_返回,
        },描边图标集.下箭头({'class':'crumbIcon'}),'发现'),
        div({'class':'detailHead','data-dsh-css':样式模块},*头子)]
        # 说明、兼容提示和详细介绍
        说明=None if 条目.get('description') is None else 取中文文本(条目['description'])
        if 说明 is not None:
            块.append(p({'class':'detailDescription','data-dsh-css':样式模块},说明))
        兼容=版本.get('compatibility') or {}
        if 兼容.get('compatible') is not True:
            块.append(自身.注意(自身.兼容句(兼容)))
        坑=自身.取坑(自身.详情标识(条目,列表值))
        块.append(div({'class':'detailDocument','data-dsh-css':样式模块},*([坑] if 坑 is not None else [])))
        # 版本列表和来源表
        版本们=[自身.版本行(条目,项,标题) for 项 in 条目.get('versions') or []]
        块.append(section({'class':'detailSection','data-dsh-css':样式模块},
            h4({'class':'sectionTitle','data-dsh-css':样式模块},'版本'),
            ul({
                'class':'versions',
                'data-dsh-css':样式模块,
                'aria-label':f'{标题} 的版本',
            },*版本们),
        ))
        表子=自身.来源表(条目,版本,日期,列表值)
        块.append(section({'class':'detailSection','data-dsh-css':样式模块},
            h4({'class':'sectionTitle','data-dsh-css':样式模块},'来源'),
            dl({'class':'facts','data-dsh-css':样式模块},*表子),
        ))
        return 块

    def 来源表(自身,条目:dict,版本:dict,日期:str,列表值:dict)->list:
        '作者、主页、源码、来源事实、发布时间、分类、标签和索引'
        表子=[]
        if 条目.get('author') is not None:
            表子.append(自身.事实('作者',条目.get('author')))
        if 条目.get('homepage') is not None:
            表子.append(自身.链接事实('主页',条目.get('homepage'),None))
        仓库=条目.get('repository')
        if isinstance(仓库,dict):
            表子.append(自身.链接事实('源代码',仓库.get('url'),仓库.get('directory')))
        for 事实 in 来源事实(条目.get('name') or '',版本):
            if 事实.种类=='package':
                种类文='软件包'
            elif 事实.种类=='registry':
                种类文='注册表'
            elif 事实.种类=='repository':
                种类文='仓库'
            elif 事实.种类=='commit':
                种类文='提交'
            elif 事实.种类=='directory':
                种类文='目录'
            else:
                raise KeyError(事实.种类)
            表子.append(自身.代码事实(种类文,事实.显示值))
        表子.append(自身.事实('发布时间',日期))
        元=列表值.get('metadata') or {}
        分类标识=(条目.get('metadata') or {}).get('category')
        if 分类标识 is not None:
            分类=(元.get('categories') or {}).get(分类标识)
            if isinstance(分类,dict):
                表子.append(自身.事实('分类',取中文文本(分类.get('title')) or 分类标识))
        已声明=(条目.get('metadata') or {}).get('labels') or []
        命中=[项 for 项 in 显示声明(元.get('labels') or {}) if 项.标识 in 已声明]
        if len(命中)>0:
            表子.append(div({'data-dsh-css':样式模块},
                dt({'data-dsh-css':样式模块},'标签'),
                dd({'class':'tags','data-dsh-css':样式模块},*[只读标签(子=项.标题) for 项 in 命中]),
            ))
        表子.append(自身.事实('插件索引',索引标签(列表值)))
        return 表子

    def 记图标失败(自身,条目:dict)->可调用:
        '这一张详情页的图标失败回调，下一轮画默认稿'
        def 记(地址:object):
            '记下失败地址并重铺'
            自身.图标失败[条目.get('name')]=地址
            自身.刷新()
        return 记

    def 兼容句(自身,兼容:dict)->str:
        '豁免或版本范围'
        if 兼容.get('exempted') is True:
            return '此版本与当前 DSH 不兼容，但你已为它设置了兼容性豁免'
        需求=兼容.get('requirements') or {}
        范围=' '.join(str(项) for 项 in 需求.values())
        运行时=兼容.get('runtimeVersion')
        return f'此版本与当前的 DSH {"" if 运行时 is None else 运行时} 不兼容，它要求 DSH {范围}'

    def 注意(自身,文句:str)->object:
        '带警告图标的提示'
        return p({'class':'notice','data-dsh-css':样式模块,'role':'note'},
            具名图标.警告16({'size':14,'aria-hidden':'true'}),
            文句,
        )

    def 版本行(自身,条目:dict,版本:dict,标题:str)->object:
        '版本上的状态标签。可安装且不是随附包时给出安装'
        # 推荐、预发布、已安装和不兼容
        当前=(条目.get('installation') or {}).get('installedVersion')==版本.get('version')
        提供=(条目.get('installation') or {}).get('status')=='provided'
        兼容=版本.get('compatibility') or {}
        可给=当前 is not True and 提供 is not True and 可安装(兼容)
        题行子=[span({'class':'strong','data-dsh-css':样式模块},版本.get('version') or '')]
        if 版本.get('version')==条目.get('defaultVersion'):
            题行子.append(只读标签(语气='info',子='推荐'))
        主体=(版本.get('version') or '').split('+',1)[0]
        if '-' in 主体:
            题行子.append(只读标签(语气='neutral',子='预发布'))
        if 当前:
            题行子.append(只读标签(语气='success',子='当前已安装'))
        if 兼容.get('compatible') is not True:
            警告文='已豁免' if 兼容.get('exempted') is True else '不兼容'
            题行子.append(只读标签(语气='warning',子=警告文))
        if 兼容.get('compatible') is True:
            元文=格式日期(版本.get('publishTimestamp') or 0,'medium')
        else:
            元文=自身.兼容句(兼容)
        项子=[div({'class':'main','data-dsh-css':样式模块},
            div({'class':'titleRow','data-dsh-css':样式模块},*题行子),
            span({'class':'meta','data-dsh-css':样式模块},元文),
        )]
        if 可给:
            def 安装(事件:object=None,版本:dict=版本):
                '确认安装这一版'
                自身.请求确认(条目,版本)

            版本文=版本.get('version')
            项子.append(按钮(子节点='安装',变体='ghost',尺寸='sm',按下=安装,
                无障碍名=f'安装 {标题} {"" if 版本文 is None else 版本文}'))
        return li({
            'class':'versionRow',
            'data-dsh-css':样式模块,
            'data-market-version':版本.get('version') or '',
        },*项子)

    def 事实(自身,名文:str,值文:object)->object:
        '一行名称和值'
        值出='' if 值文 is None else str(值文)
        return div({'data-dsh-css':样式模块},dt({'data-dsh-css':样式模块},名文),dd({'data-dsh-css':样式模块},值出))

    def 代码事实(自身,名文:str,值文:object)->object:
        '值放在 code 里'
        return div({'data-dsh-css':样式模块},
            dt({'data-dsh-css':样式模块},名文),
            dd({'data-dsh-css':样式模块},code({},'' if 值文 is None else str(值文))),
        )

    def 链接事实(自身,名文:str,网址:object,目录:object)->object:
        '新标签打开。仓库可以带目录'
        值子=[a({
            'class':'link',
            'data-dsh-css':样式模块,
            'href':网址 or '',
            'target':'_blank',
            'rel':'noopener noreferrer',
        },网址 or '')]
        if 目录 is not None:
            值子.append(' ')
            值子.append(code({},str(目录)))
        return div({'data-dsh-css':样式模块},
            dt({'data-dsh-css':样式模块},名文),
            dd({'data-dsh-css':样式模块},*值子),
        )
