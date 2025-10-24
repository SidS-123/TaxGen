import os
import json
import tempfile

from sfg.persistence.store import Store


def test_store_save_profile_and_dataframe(tmp_path):
    st = Store(base_dir=str(tmp_path))
    class P: 
        def __init__(self):
            self.seed = 1
        def to_dict(self):
            return {"a":1}
    p = P()
    ppath = st.save_profile(p, "p.json")
    assert os.path.exists(ppath)
    dpath = st.save_dataframe(__import__('pandas').DataFrame([{"x":1}]), "d.csv")
    assert os.path.exists(dpath)
    # metadata should contain entries
    meta = json.loads(open(st.meta_file).read())
    assert ppath in meta and dpath in meta
