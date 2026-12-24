"""Joint orthogonal rotation diagnostic, inspired by Joint-ITQ (not full paper reproduction)."""
import torch
from .model import hard_sign

@torch.no_grad()
def rotation_probe(w,rank,iterations=12):
    # Balanced truncated SVD: product is invariant under shared right rotation.
    w=w.detach().cpu().float()
    u,s,vh=torch.linalg.svd(w,full_matrices=False)
    a=u[:,:rank]*s[:rank].sqrt(); b=vh[:rank].T*s[:rank].sqrt()
    # Unit RMS rows remove the trivial scale dependence of the binary alignment objective.
    aa=a/a.square().mean(1,keepdim=True).sqrt().clamp_min(1e-12)
    bb=b/b.square().mean(1,keepdim=True).sqrt().clamp_min(1e-12)
    z=torch.cat((aa,bb)); r=torch.eye(rank)
    def objective(r):
        x=z@r; return float((x-hard_sign(x)).square().mean())
    hist=[objective(r)]
    for _ in range(iterations):
        p,_,qh=torch.linalg.svd(z.T@hard_sign(z@r),full_matrices=False); r=p@qh; hist.append(objective(r))
    norm=w.norm().clamp_min(1e-12)
    def quant(x,y):
        # Row RMS scales + least-squares latent scales (fit to original weight).
        A=hard_sign(x)*x.square().mean(1,keepdim=True).sqrt(); B=hard_sign(y)*y.square().mean(1,keepdim=True).sqrt()
        gram=(A.T@A)*(B.T@B); rhs=(A*(w@B)).sum(0)
        scale=torch.linalg.solve(gram+torch.eye(rank)*max(float(gram.diag().mean())*1e-6,1e-12),rhs)
        return float(((A*scale)@B.T-w).norm()/norm)
    return {'shape':list(w.shape),'rank':rank,'iterations':iterations,'alignment_loss':hist,
            'svd_relative_error':float((a@b.T-w).norm()/norm),
            'rotation_product_relative_error':float(((a@r)@(b@r).T-a@b.T).norm()/norm),
            'binary_unrotated_relative_error':quant(a,b),'binary_rotated_relative_error':quant(a@r,b@r)}
