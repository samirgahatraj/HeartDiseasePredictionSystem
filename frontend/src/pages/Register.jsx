import {useState} from "react";
import axios from "axios";
import {useNavigate} from "react-router-dom";


function Register(){

const navigate=useNavigate();


const [form,setForm]=useState({

name:"",
email:"",
password:""

});



const handleChange=(e)=>{

setForm({

...form,

[e.target.name]:e.target.value

});

};



const registerUser=async()=>{


try{


const response=await axios.post(

"http://127.0.0.1:5000/register",

form

);


alert(response.data.message);


navigate("/");


}

catch(error){

alert("Registration Failed");

}


};



return(

<div className="container mt-5">


<div className="row justify-content-center">


<div className="col-md-5">


<div className="card shadow p-4">


<h2 className="text-center">

Create Account

</h2>



<input

className="form-control mb-3"

name="name"

placeholder="Full Name"

onChange={handleChange}

/>



<input

className="form-control mb-3"

name="email"

placeholder="Email"

onChange={handleChange}

/>



<input

className="form-control mb-3"

type="password"

name="password"

placeholder="Password"

onChange={handleChange}

/>



<button

className="btn btn-success w-100"

onClick={registerUser}

>

Register

</button>



<button

className="btn btn-link w-100"

onClick={()=>navigate("/")}

>

Already have account? Login

</button>



</div>


</div>


</div>


</div>


);


}


export default Register;