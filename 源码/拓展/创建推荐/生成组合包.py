'只接纳新名字的组合包，并且补丁只添加它自己的行。包根是真实目录，补丁行是 insert 里的一条，导出入口是运行时文件'
from __future__ import annotations
lazy import os,json,stat,yaml

__all__=['生成组合包工具']

运行时拓展名=('.js','.mjs','.cjs')

class 生成组合包工具:
    '检查模型写下的组合包文件是否可安装'

    @staticmethod
    def 校验生成组合包(目录:str,名字:str):
        '安装进配置档之前检查模型写下的文件。不执行代码'
        #清单名、版本和 dsh.bundle.patch 必须对上
        清单路径=生成组合包工具.定位包内文件(目录,'package.json')
        with open(清单路径,'r',encoding='utf-8') as 文件:
            清单=json.loads(文件.read())
        if not isinstance(清单,dict) or 清单.get('name')!=名字 or not isinstance(清单.get('version'),str) or len(清单['version'])==0:
            raise ValueError('生成的包标识非法。')
        清单声明=清单.get('dsh')
        if not isinstance(清单声明,dict) or not isinstance(清单声明.get('bundle'),dict) or 清单声明['bundle'].get('patch')!='./cordis.patch.yml':
            raise ValueError('生成的包必须声明 dsh.bundle.patch="./cordis.patch.yml"。')
        补丁路径=生成组合包工具.定位包内文件(目录,清单['dsh']['bundle']['patch'])
        with open(补丁路径,'r',encoding='utf-8') as 补丁文件:
            文本=补丁文件.read()
        try:
            补丁=yaml.safe_load(文本)
        except yaml.YAMLError:
            raise ValueError('生成的补丁必须是普通 YAML，不能带自定义标签或 include。')
        if not isinstance(补丁,list) or len(补丁)==0:
            raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
        #每条只能是 insert，id 必须以包名开头，入口必须已构建
        标识=set()
        for 操作 in 补丁:
            if not isinstance(操作,dict) or set(操作.keys())!={'insert'}:
                raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
            插入=操作['insert']
            if not isinstance(插入,list) or len(插入)==0:
                raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
            for 补丁行 in 插入:
                if not isinstance(补丁行,dict) or not isinstance(补丁行.get('id'),str) or len(补丁行['id'])==0 or not isinstance(补丁行.get('name'),str) or len(补丁行['name'])==0:
                    raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
                if 'group' in 补丁行 and 补丁行['group'] is not False:
                    raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
                if not 补丁行['id'].startswith(名字+':') or 补丁行['id'] in 标识 or (补丁行['name']!=名字 and not 补丁行['name'].startswith(名字+'/')):
                    raise ValueError('生成的组合包只能追加本包内名称唯一的行。')
                标识.add(补丁行['id'])
                if 清单.get('exports') is None:
                    目标=(清单.get('main') or './index.js') if 补丁行['name']==名字 else './'+补丁行['name'][len(名字)+1:]
                else:
                    try:
                        相对='.' if 补丁行['name']==清单['name'] else './'+补丁行['name'][len(清单['name'])+1:]
                        目标=生成组合包工具.解开导出(清单.get('exports'),相对,True)
                    except Exception:
                        目标=None
                if 目标 is None or os.path.splitext(目标)[1] not in 运行时拓展名:
                    raise ValueError(f'安装前必须先构建并导出 {补丁行["name"]} 的运行时入口。')
                入口=生成组合包工具.定位包内文件(目录,目标)
                if not stat.S_ISREG(os.lstat(入口).st_mode):
                    raise ValueError(f'{补丁行["name"]} 的运行时入口必须是已构建的文件。')
        生成组合包工具.校验链接(os.path.realpath(目录),目录)

    @staticmethod
    def 解开导出(节点:object,相对:str,在根:bool)->str|None:
        '条件导出取 import、require、default、node 里的第一个字符串'
        if isinstance(节点,str):
            return 节点 if not 在根 or 相对=='.' else None
        if isinstance(节点,list):
            for 导出项 in 节点:
                命中=生成组合包工具.解开导出(导出项,相对,在根)
                if isinstance(命中,str):
                    return 命中
            return None
        if isinstance(节点,dict):
            if 在根 and any(isinstance(导出键,str) and 导出键.startswith('.') for 导出键 in 节点):
                if 相对 not in 节点:
                    return None
                return 生成组合包工具.解开导出(节点[相对],相对,False)
            for 导出条件 in ('import','require','default','node'):
                if 导出条件 in 节点:
                    return 生成组合包工具.解开导出(节点[导出条件],相对,False)
            return None
        return None

    @staticmethod
    def 校验链接(包根:str,目录:str):
        '相对链接在组合包被拷出工作区之后仍然要能工作'
        for 目录项 in os.scandir(目录):
            if 目录项.is_symlink():
                链接=os.readlink(目录项.path)
                if os.path.isabs(链接):
                    raise ValueError('生成的组合包内链接必须是相对路径，并且留在组合包内。')
                生成组合包工具.定位包内文件(包根,os.path.normpath(os.path.join(os.path.dirname(目录项.path),链接)))
            elif 目录项.is_dir(follow_symlinks=False):
                生成组合包工具.校验链接(包根,目录项.path)

    @staticmethod
    def 定位包内文件(目录:str,文件:str)->str:
        '真实路径必须留在保留目录里'
        真实根目录=os.path.realpath(目录)
        路径=os.path.realpath(os.path.join(目录,文件))
        if not 路径.startswith(真实根目录+os.sep):
            raise ValueError('生成的组合包文件必须留在保留目录内。')
        return 路径
