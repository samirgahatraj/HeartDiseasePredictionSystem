import Navbar from "../components/Navbar";
import { useNavigate } from "react-router-dom";


function Dashboard(){

const name = localStorage.getItem("name");
const navigate = useNavigate();


return(

<>

<Navbar/>


<div className="container mt-5">


<div className="card shadow p-5 text-center">


<h1>

Welcome {name}

</h1>


<p className="lead">

AI Based Heart Disease Prediction System

</p>



<div className="row mt-4">


<div className="col-md-4">

<div 
className="card p-4"
style={{cursor:"pointer"}}
onClick={()=>navigate("/prediction")}
>

<h4>
Prediction
</h4>

<p>
Check your heart disease risk using Machine Learning
</p>

</div>

</div>




<div className="col-md-4">

<div 
className="card p-4"
style={{cursor:"pointer"}}
onClick={()=>navigate("/history")}
>

<h4>
History
</h4>

<p>
View previous prediction records
</p>

</div>

</div>





<div className="col-md-4">

<div 
className="card p-4"
style={{cursor:"pointer"}}
onClick={()=>navigate("/feedback")}
>

<h4>
Feedback
</h4>

<p>
Share your experience
</p>

</div>

</div>


</div>


</div>


</div>


</>

);


}


export default Dashboard;