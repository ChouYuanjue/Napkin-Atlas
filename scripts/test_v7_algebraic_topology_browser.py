"""Real Chromium integration of Neon's labs 61–72, sharing fixtures with the foundations batch."""
import test_v7_foundations_browser as smoke
smoke.SLUGS=["chebotarev-frobenius-density","ray-class-artin-map","surface-gluing-cw","fundamental-group-loops","brouwer-fta-winding","naturality-yoneda-lab","snake-lemma-chaser","simplicial-boundary-lab","mayer-vietoris-stepper","excision-local-homology","cellular-homology-calc","cochain-ext-lab"]
if __name__=='__main__':smoke.main()
