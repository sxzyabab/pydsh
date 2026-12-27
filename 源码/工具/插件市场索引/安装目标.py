'安装目标：把已校验的精确版本翻成 pip 接受的安装说明'
from __future__ import annotations
__all__=('安装目标工具',)

class 安装目标工具:
    '把已校验的精确版本翻成安装说明。入参是索引载荷里的版本，出口是安装参数'

    @staticmethod
    def 市场安装目标(名称:str,版本:dict)->dict:
        '安装一个精确版本：PyPI 是 name==version；Git 是钉住提交的 git+https，包目录带 #subdirectory='
        来源=版本['source']
        if 来源['type']=='pypi':
            结果={'spec':名称+'=='+版本['version']}
            if 'registry' in 来源:
                结果['registry']=来源['registry']
            return 结果
        仓库=来源['url'] if 来源['url'].endswith('.git') else 来源['url']+'.git'
        包目录='' if 'path' not in 来源 else '#subdirectory='+来源['path']
        return {'spec':'git+'+仓库+'@'+来源['commit']+包目录}
