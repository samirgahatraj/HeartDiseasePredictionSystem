import { useNavigate } from "react-router-dom";


function Navbar(){

const navigate = useNavigate();


return(

<nav className="navbar navbar-expand-lg navbar-dark bg-primary">

<div className="container">


<a className="navbar-brand">

Heart Disease AI

</a>


<div>


<button 
className="btn btn-light me-2"
onClick={()=>navigate("/dashboard")}
>

Dashboard

</button>


<button 
className="btn btn-danger"
onClick={()=>{

localStorage.clear();

navigate("/");

}}
>

Logout

</button>


</div>


</div>

</nav>

);


}


export default Navbar;