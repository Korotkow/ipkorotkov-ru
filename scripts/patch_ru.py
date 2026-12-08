#!/usr/bin/env python3
import os
base=os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(base,"loader13.py"),encoding="utf-8").read(),"loader13.py","exec"))
exec(compile(open(os.path.join(base,"publish_cnc.py"),encoding="utf-8").read(),"publish_cnc.py","exec"))
