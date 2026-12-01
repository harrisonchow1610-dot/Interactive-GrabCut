"""Small synthetic regression suite: python test_mask_postprocess.py"""
import base64
import unittest

import cv2
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.mask_postprocess import router, optimize_mask

class MaskTests(unittest.TestCase):
    def setUp(self):
        self.mask = np.zeros((80,80), np.uint8)
        self.mask[20:60,20:60] = 255
        self.mask[35:39,35:39] = 0
        self.mask[5:7,5:7] = 255
    def test_identity(self):
        mask, alpha = optimize_mask(self.mask)
        np.testing.assert_array_equal(mask,self.mask)
        np.testing.assert_array_equal(alpha,self.mask)
    def test_components(self):
        mask, _ = optimize_mask(self.mask, min_area=10, max_hole=20)
        self.assertEqual(int(mask[5,5]),0)
        self.assertEqual(int(mask[36,36]),255)
        self.assertEqual(int(mask[0,0]),0)
    def test_morphology(self):
        expanded,_ = optimize_mask(self.mask, shift=2)
        contracted,_ = optimize_mask(self.mask, shift=-2)
        self.assertGreater(np.count_nonzero(expanded),np.count_nonzero(self.mask))
        self.assertLess(np.count_nonzero(contracted),np.count_nonzero(self.mask))
        smoothed,_ = optimize_mask(self.mask, smooth=2)
        self.assertTrue(np.isin(smoothed,[0,255]).all())
    def test_feather(self):
        mask,alpha=optimize_mask(self.mask,feather=3)
        np.testing.assert_array_equal(mask,self.mask)
        self.assertTrue(((alpha>0)&(alpha<255)).any())
        for v in (0,255):
            m,a=optimize_mask(np.full((8,8),v,np.uint8),feather=3)
            self.assertEqual(m.shape,a.shape)
            if v==0:self.assertFalse(a.any())
    def test_endpoint(self):
        app=FastAPI();app.include_router(router,prefix='/api/v1')
        client=TestClient(app)
        def png(v):return cv2.imencode('.png',v)[1].tobytes()
        original=np.full((80,80,3),(30,90,180),np.uint8)
        files={'original':('image.png',png(original),'image/png'),'mask':('mask.png',png(self.mask),'image/png')}
        response=client.post('/api/v1/mask-postprocess',files=files,data={'min_area':'10','max_hole':'20','feather':'3'})
        self.assertEqual(response.status_code,200,response.text[:200])
        data=response.json()['data']
        result=cv2.imdecode(np.frombuffer(base64.b64decode(data['result_png']),np.uint8),cv2.IMREAD_UNCHANGED)
        self.assertEqual(result.shape,(80,80,4))
        self.assertTrue(((result[:,:,3]>0)&(result[:,:,3]<255)).any())
        self.assertEqual(client.post('/api/v1/mask-postprocess',files=files,data={'shift':'21'}).status_code,422)
        bad={**files,'mask':('bad.png',png(self.mask[:20]),'image/png')}
        self.assertEqual(client.post('/api/v1/mask-postprocess',files=bad).status_code,400)
if __name__=='__main__':unittest.main()
